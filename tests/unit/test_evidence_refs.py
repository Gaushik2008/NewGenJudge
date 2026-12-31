"""Deterministic evidence reference resolver: stable ids, validation, unique-match recovery and logging."""
import json
from pathlib import Path

from ngj.evidence_refs import Reference, build_record

ROOT = Path(__file__).resolve().parents[2]


def docs():
    return {
        1: {"text": "PURCHASE ORDER dated 1 February 2026. Buyer Meera Garments. Total Rs 3,60,000.", "stance": "admitted", "side": "A", "title": "PO"},
        2: {"text": "Email from Meera Garments, 27 February 2026: We reject lot 2 delivered on 24 February under clause 4. The shade differs from the approved swatch. Signed: Farida, partner.", "stance": "admitted", "side": "B", "title": "Rejection email"},
        3: {"text": "Email from the Mill, 2 March 2026: We accept the rejection and will collect the rolls.", "stance": "admitted", "side": "B", "title": "Mill reply"},
    }


def test_every_document_paragraph_and_span_has_a_stable_identifier():
    idx = build_record(docs(), {"A": "claimant statement", "B": "respondent statement"})
    assert [d.ordinal for d in idx.docs if d.kind == "document"] == ["D1", "D2", "D3"]
    for d in idx.docs:
        assert d.content_id and len(d.content_id) == 12
        assert d.pages and d.paras and d.spans
        assert all(s.span_id.startswith(d.doc_id) for s in d.spans)
    # stable across rebuilds of the same record
    stmts = {"A": "claimant statement", "B": "respondent statement"}
    again = build_record(docs(), stmts)
    assert [d.content_id for d in again.docs] == [d.content_id for d in idx.docs]
    assert [s.span_id for d in again.docs for s in d.spans] == [s.span_id for d in idx.docs for s in d.spans]


def test_an_exact_quotation_is_located_with_its_span_and_amounts():
    idx = build_record(docs())
    r = idx.resolve(Reference(quote="We reject lot 2 delivered on 24 February under clause 4.", doc_ref="#2"))
    assert r.status == "exact" and r.located
    assert r.match.ordinal == "D2" and r.match.span_id
    assert "160000" not in r.amounts_in_passage  # no amount in that sentence
    r2 = idx.resolve(Reference(quote="Total Rs 3,60,000", doc_ref="#1"))
    assert r2.status == "exact" and r2.amounts_in_passage == ["360000"]


def test_a_wrong_document_is_recovered_only_on_a_unique_verified_match_and_logged():
    idx = build_record(docs())
    quote = "We reject lot 2 delivered on 24 February under clause 4. The shade differs from the approved swatch."
    r = idx.resolve(Reference(quote=quote, doc_ref="#1"))  # model named the PO wrongly
    assert r.status == "recovered_wrong_document"
    assert r.match.ordinal == "D2"
    assert r.recovery == {"from": "#1", "to": "D2", "to_legacy": "#2", "reason": "unique verified match in the supplied record"}
    assert any(e["recovered"] and e["matched_doc"] == "D2" for e in idx.log)


def test_an_ambiguous_passage_is_never_silently_substituted():
    d = docs()
    d[4] = {"text": "We reject lot 2 delivered on 24 February under clause 4. The shade differs from the approved swatch.", "stance": "admitted", "title": "Duplicate rejection"}
    idx = build_record(d)
    r = idx.resolve(Reference(quote="The shade differs from the approved swatch", doc_ref="#1"))
    assert r.status == "ambiguous_document" and r.candidates
    assert r.match is None


def test_missing_and_weak_quotes_are_reported_not_guessed():
    idx = build_record(docs())
    assert idx.resolve(Reference(quote="words that appear nowhere in the record at all")).status == "not_found"
    weak = idx.resolve(Reference(quote="shade differs"))
    assert weak.status == "weak_quote" and not weak.located
    empty = idx.resolve(Reference(quote=""))
    assert empty.status == "empty_quote"


def test_reference_existence_is_distinct_from_proposition_support():
    # the resolver locates the words; it makes no claim that they prove the legal proposition
    idx = build_record(docs())
    r = idx.resolve(Reference(quote="We accept the rejection and will collect the rolls.", doc_ref="#3"))
    assert r.located and r.status == "exact"
    # nothing here says the rejection was lawful or the contract valid: that is the rule layer's job
    assert "lawful" not in r.note.lower()


def test_speaker_date_and_amount_validation():
    idx = build_record(docs())
    r = idx.resolve(Reference(quote="We reject lot 2 delivered on 24 February under clause 4.", doc_ref="#2",
                             speaker="Meera Garments", claimed_date="27 February 2026"))
    assert r.speaker_ok is True and r.date_ok is True
    bad_speaker = idx.resolve(Reference(quote="We reject lot 2 delivered on 24 February under clause 4.", doc_ref="#2",
                                         speaker="Narmada Mill"))
    assert bad_speaker.speaker_ok is False


def test_f03_misattributed_rejection_is_recovered_to_the_email():
    case = json.loads((ROOT / "benchmarks/judge_cases_v4/F03-both.json").read_text())
    ds = {i + 1: {"text": f"{e['title']}. {e['text']}", "stance": e["stance"], "side": e["side"]}
          for i, e in enumerate(case["evidence"])}
    idx = build_record(ds)
    quote = "We reject lot 2 delivered on 24 February under clause 4 of our order."
    r = idx.resolve(Reference(quote=quote, doc_ref="#1"))
    assert r.status == "recovered_wrong_document" and r.match.ordinal == "D3"  # evidence index 3 = rejection email


def test_w13_receipt_is_located_but_does_not_establish_authority():
    case = json.loads((ROOT / "benchmarks/judge_cases_v3/W13-b.json").read_text())
    ds = {i + 1: {"text": f"{e['title']}. {e['text']}", "stance": e["stance"], "side": e["side"]}
          for i, e in enumerate(case["evidence"])}
    idx = build_record(ds)
    r = idx.resolve(Reference(quote="Received from Sharma Tile House, Ajmer, Rs 1,10,000 in cash", doc_ref="#2"))
    assert r.located and r.match.ordinal == "D2"
    # the receipt is signed by Vikas alone: speaker metadata must not make him the principal
    doc = idx.by_ordinal[r.match.ordinal]
    assert "Royal Ceramics" not in (doc.author or "")
