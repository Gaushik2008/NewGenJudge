"""Paragraphs, quotations, reporter holdings, treatment, amendments, State law, constitutional triage, review."""
from datetime import date

import pytest
from sqlalchemy import select

from ngj.constitutional import applicability
from ngj.debate_engine.schemas import JudgmentRef, Point
from ngj.debate_engine.validate import Corpus, check
from ngj.legal_engine import amendments, registry
from ngj.precedent_engine import authority, structure
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentParagraph, Treatment


def J(session, key):
    return session.scalar(select(Judgment).where(Judgment.key == key))


def point(**ref):
    return Point(issue_id="I1", claim="Unfair one-sided terms in a builder agreement do not bind the flat purchaser.",
                 basis="law", reasoning="See the cited authority.", judgments=[JudgmentRef(**ref)])


# ---- paragraphs and quotations -------------------------------------------------------------------
def test_paragraph_numbers_are_kept_exactly_as_printed(session, client):
    j = J(session, "pioneer-urban-2019")
    numbers = [p.number for p in j.paragraphs]
    assert numbers[:6] == ["1", "2", "3", "3.1", "3.2", "3.3"] and "3.7" in numbers
    p = client.get("/legal/judgments/pioneer-urban-2019/paragraphs/3.7").json()
    assert p["page"] == 1174 and "not interested in taking possession" in " ".join(p["text"].split())
    assert client.get("/legal/judgments/pioneer-urban-2019/paragraphs/999").status_code == 404


def test_unnumbered_judgment_has_no_invented_paragraphs(session, client):
    assert J(session, "maula-bux-1969").paragraphs == []
    r = client.get("/legal/judgments/maula-bux-1969/paragraphs").json()
    assert r["numbered"] is False and r["paragraphs"] == []
    assert "cite it by page" in client.get("/legal/judgments/maula-bux-1969/paragraphs/3").json()["detail"]
    q = client.post("/legal/judgments/maula-bux-1969/quote", json={
        "quote": "Where loss in terms of money can be determined, the party claiming compensation must prove the loss suffered by him"}).json()
    assert q == {"key": "maula-bux-1969", "found": True, "page": 934, "paragraph": None, "match": "exact", "similarity": 1.0}


def test_quotation_matching_is_exact_or_near_but_never_loose(session):
    j = J(session, "pioneer-urban-2019")
    pages = [(p.scr_page, p.text) for p in j.pages]
    paras = [structure.Para(p.number, p.ordinal, p.page, p.start, p.text) for p in j.paragraphs]
    exact = structure.find_quote("was not interested in taking possession of the apartment on account of the inordinate delay of almost 3 years", pages, paras)
    assert exact["match"] == "exact" and exact["paragraph"] == "3.7" and exact["page"] == 1174
    near = structure.find_quote("was not interested in taking possesion of the apartment on account of the inordinate delay of almost 3 years", pages, paras)
    assert near and near["match"] == "near" and near["similarity"] >= 0.92
    assert structure.find_quote("was very interested in taking possession of the villa despite the short delay of 3 weeks", pages, paras) is None
    assert structure.find_quote("the purchaser shall forfeit every rupee paid and has no remedy whatsoever in any forum", pages, paras) is None


@pytest.mark.parametrize("ref,problem,after", [
    ({"key": "pioneer-urban-2019", "paragraph": "412"}, "paragraph '412' does not exist", {"paragraph": None}),
    ({"key": "maula-bux-1969", "paragraph": "7"}, "has no numbered paragraphs; cite by page", {"paragraph": None}),
    ({"key": "pioneer-urban-2019", "quote": "the builder may forfeit the whole deposit at its sole pleasure without recourse"},
     "quoted words are not in that judgment", {"quote": None}),
    ({"key": "pioneer-urban-2019", "paragraph": "1", "quote": "was not interested in taking possession of the apartment on account of the inordinate delay of almost 3 years"},
     "are in paragraph 3.7, not 1", {"paragraph": "3.7", "scr_page": 1174}),
    ({"key": "state-v-nobody-2031", "paragraph": "4"}, "not in the verified corpus", None),
])
def test_bad_paragraph_quote_and_case_references_are_refused(session, ref, problem, after):
    pt = point(**ref)
    keep, problems = check(Corpus(session), pt, set())
    assert keep and any(problem in p for p in problems), problems
    if after is None:
        assert pt.judgments == []
    else:
        got = pt.judgments[0].model_dump()
        assert all(got[k] == v for k, v in after.items())


def test_a_good_paragraph_reference_is_kept_and_pinned_to_its_page(session):
    pt = point(key="pioneer-urban-2019", paragraph="3.7")
    keep, problems = check(Corpus(session), pt, set())
    # the paragraph exists and is pinned; that it reports a party's submission is flagged separately
    flagged = [p for p in problems if "paragraph" in p]
    assert keep and len(flagged) == 1 and "reports what a party argued" in flagged[0]
    assert (pt.judgments[0].paragraph, pt.judgments[0].scr_page) == ("3.7", 1174)


# ---- reporter holdings and treatment -------------------------------------------------------------
def test_headnote_holdings_are_stored_as_the_reporters_words_unreviewed(session, client):
    r = client.get("/legal/judgments/maula-bux-1969/reasoning").json()
    assert r["disposition"] == "Appeal(s) allowed" and len(r["holdings"]) >= 2
    assert all(h["kind"] == "reporter_headnote_holding" and h["review_status"] == "unreviewed" for h in r["holdings"])
    assert "Earnest money" in r["holdings"][0]["text"]
    assert "not a lawyer-confirmed" not in r["holdings"][0]["text"] and "obiter" in r["not_extracted"]
    kn = client.get("/legal/judgments/kailash-nath-2015/reasoning").json()
    assert any(643 in h["report_pages"] for h in kn["holdings"])      # the reporter's own page pinpoints


def test_treatment_comes_from_headnote_passages_and_resolves_only_real_citations(session):
    mb, fc = J(session, "maula-bux-1969"), J(session, "fateh-chand-1963")
    rows = session.scalars(select(Treatment).where(Treatment.citing_id == mb.id)).all()
    relied = [t for t in rows if t.cited_id == fc.id]
    assert relied and relied[0].treatment == "relied_on" and relied[0].source == "reporter_headnote"
    assert "relied on" in relied[0].passage.lower() and relied[0].review_status == "unreviewed"
    t = authority.treatment_of(session, fc)
    assert t["status"] == "treated_without_adverse_note" and "this corpus only" in t["coverage"]
    assert {n["by"] for n in t["notes"]} >= {"maula-bux-1969"}
    unknown = authority.treatment_of(session, J(session, "rutu-mihir-panchal-2025"))
    assert unknown["status"] == "treatment_unknown"
    assert any("Subsequent treatment unknown" in f for f in authority.classify(J(session, "rutu-mihir-panchal-2025"), None, session).flags)


def test_adverse_treatment_restricts_reliance_but_is_not_called_overruled_without_review(session):
    fc, mb = J(session, "fateh-chand-1963"), J(session, "maula-bux-1969")
    t = Treatment(citing_id=mb.id, cited_id=fc.id, cited_text="Fateh Chand [1964] 1 SCR 515", treatment="overruled",
                  passage="Fateh Chand v. Balkishan Dass, [1964] 1 S.C.R. 515, overruled.", source="reporter_headnote")
    session.add(t)
    session.flush()
    a = authority.classify(fc, None, session)
    assert a.status == "uncertain" and a.requires_review                    # not "overruled": no reviewer has confirmed it
    assert any("records this case as overruled" in f and "not yet confirmed by a reviewer" in f for f in a.flags)
    session.rollback()
    assert authority.classify(fc, None, session).status == "binding"


def test_mirror_sourced_text_is_never_labelled_officially_verified(session):
    statuses = {j.verification_status for j in session.scalars(select(Judgment))}
    assert statuses <= {"mirror_sourced_official_reporter", "mirror_sourced_court_copy"} and "officially_verified" not in statuses


# ---- amendments and temporal statute queries -----------------------------------------------------
def test_amendment_footnotes_are_parsed_into_dated_events():
    e = amendments.parse_footnotes(["<sup>1</sup>. Subs. by Act 18 of 2018, s 3, for section 10 (w.e.f. 1-10-2018).<hr/>"])
    assert e == [{"action": "substituted", "by": "Act 18 of 2018", "effective_date": "2018-10-01", "effective_source_text": "1-10-2018",
                  "note": "1. Subs. by Act 18 of 2018, s 3, for section 10 (w.e.f. 1-10-2018)."}]
    assert amendments.parse_footnotes(["1. See now the Limitation Act, 1963."]) == []
    undated = amendments.parse_footnotes(["1. Ins. by Act 4 of 1938, s. 2."])
    assert undated[0]["effective_date"] is None and amendments.as_of(undated, date(2020, 1, 1))["status"] == "amendment_dates_unknown"


def test_temporal_query_refuses_to_pass_off_later_text_as_the_old_law(session, client):
    before = registry.provision_on(session, "specific-relief-act-1963", "10", date(2017, 5, 1), date(2019, 6, 1))
    assert before["text_on_dispute_date"]["status"] == "later_amended_text_only" and before["requires_review"]
    assert "wording in force on that date is not in the corpus" in before["text_on_dispute_date"]["explanation"]
    assert before["text_on_proceeding_date"]["status"] == "text_applicable" and before["historical_text_available"] is False
    after = client.get("/legal/acts/specific-relief-act-1963/provisions/10/as-of?dispute_date=2019-01-01").json()
    assert after["text_on_dispute_date"]["status"] == "text_applicable"
    plain = registry.provision_on(session, "contract-act-1872", "73", date(1947, 8, 5))
    assert plain["text_on_dispute_date"]["status"] == "no_amendments_recorded" and plain["act_on_dispute_date"]["status"] == "in_force"
    early = registry.provision_on(session, "consumer-protection-act-2019", "69", date(2018, 1, 1))
    assert early["act_on_dispute_date"]["status"] == "commencement_unverified"
    assert client.get("/legal/acts/contract-act-1872/provisions/999/as-of?dispute_date=2020-01-01").status_code == 404


# ---- Tamil Nadu pack -----------------------------------------------------------------------------
def test_tamil_nadu_tenancy_act_is_loaded_with_its_source_caveat(session, client):
    acts = {a["key"]: a for a in client.get("/legal/acts").json()}
    tn = acts["tn-tenancy-act-2017"]
    assert tn["territory"] == "Tamil Nadu" and tn["provisions"] == 47 and tn["commencement_date"] is None
    assert "by notification" in tn["commencement_source_text"]
    s11 = client.get("/legal/acts/tn-tenancy-act-2017/provisions/11").json()
    assert s11["title"] == "Security deposit" and "three times the monthly rent" in " ".join(s11["text"].split())
    assert registry.status_on(session.query(registry.Act).filter_by(key="tn-tenancy-act-2017").one(), date(2024, 1, 1))["status"] == "commencement_unverified"
    assert acts["madras-city-civil-court-act-1892"]["provisions"] == 18


def test_state_law_is_retrieved_only_for_that_state(session):
    from ngj.orchestration.research import research
    q = "security deposit refund after the tenant vacated the premises under the tenancy agreement"
    tn = research(session, q, "rental", "Tamil Nadu")
    assert any(s["act_key"] == "tn-tenancy-act-2017" and s["number"] == "11" for s in tn["statutes"])
    for elsewhere in ("Karnataka", None):
        assert all(s["act_key"] != "tn-tenancy-act-2017" for s in research(session, q, "rental", elsewhere)["statutes"])


def test_tenancy_pointers_do_not_assume_the_act_applies(client, signup, session):
    from ngj.cases.models import Case
    from ngj.jurisdiction_engine import rules
    a = signup("t")
    body = {"title": "Deposit kept by landlord", "dispute_date": "2026-08-31",
            "summary": "My landlord has kept the security deposit after I vacated the flat under our rental agreement."}
    tn = rules.assess(session, session.get(Case, client.post("/cases", json={**body, "state": "Tamil Nadu"}, headers=a).json()["id"]))
    forum = next(f for f in tn["forums"] if f["forum"].startswith("Rent Authority"))
    assert {p["act_key"] for p in forum["provisions"]} == {"tn-tenancy-act-2017"} and "11" in {p["number"] for p in forum["provisions"]}
    assert "not decided here" in forum["check"] and "not independently verified" in forum["check"]
    assert any("Do not assume the Tamil Nadu tenancy Act applies" in f for f in tn["flags"])
    ka = rules.assess(session, session.get(Case, client.post("/cases", json={**body, "state": "Karnataka"}, headers=a).json()["id"]))
    assert not any(f["forum"].startswith("Rent Authority") for f in ka["forums"])
    assert any("No tenancy pack is loaded for this State" in f for f in ka["flags"])


# ---- constitutional applicability ----------------------------------------------------------------
PRIVATE = ["A freelance developer says a client has not paid the final invoice under their written contract.",
           "My landlord has kept the security deposit after I vacated the flat.",
           "The seller delivered a defective washing machine and refuses a refund despite the warranty.",
           "The supplier delivered three weeks late and the buyer claims the agreed sum per day of delay.",
           "My business partner has not shared the profits of our firm as the partnership deed requires."]


@pytest.mark.parametrize("text", PRIVATE)
def test_fundamental_rights_are_not_applied_to_private_disputes(text):
    r = applicability.assess(text)
    by = {a["article"]: a for a in r["articles"]}
    assert r["nature"] == "private_civil" and not r["state_actor_indicated"]
    assert all(by[a]["relevance"] == "not_applicable" for a in ("13", "14", "19", "21", "32", "226", "300A", "136", "137", "142"))
    assert by["141"]["relevance"] == "relevant" and "ratio" in by["141"]["why"]


@pytest.mark.parametrize("text,nature,relevant,indirect", [
    ("The Municipal Corporation demolished my shop without notice or compensation; I seek a writ of mandamus.", "public_law", {"14", "226", "300A", "141"}, {"13", "32"}),
    ("The State Housing Board cancelled my allotment and forfeited the deposit under its contract with me.", "state_as_contracting_party", {"141"}, {"14", "226"}),
    ("The licensing authority refused to renew my trade licence and issued a closure order; I want it quashed.", "public_law", {"14", "226", "141"}, {"19"}),
    ("The electricity board, a statutory body, disconnected supply over a disputed bill under the supply agreement.", "state_as_contracting_party", {"141"}, {"14", "226"}),
])
def test_state_action_brings_constitutional_provisions_into_view_with_review(text, nature, relevant, indirect):
    r = applicability.assess(text)
    by = {a["article"]: a["relevance"] for a in r["articles"]}
    assert r["nature"] == nature and r["requires_review"]
    assert {a for a, v in by.items() if v == "relevant"} == relevant
    assert indirect <= {a for a, v in by.items() if v == "indirectly_relevant"}
    assert by["142"] == "not_applicable" and by["137"] == "not_applicable"


def test_legal_aid_directive_principle_is_a_pointer_not_a_claim():
    r = applicability.assess("The builder has not refunded my booking amount under the agreement and I cannot afford a lawyer.")
    a39 = next(a for a in r["articles"] if a["article"] == "39A")
    assert a39["relevance"] == "indirectly_relevant" and "cannot be sued upon" in a39["why"]
    assert next(a for a in applicability.assess(PRIVATE[0])["articles"] if a["article"] == "39A")["relevance"] == "not_applicable"


# ---- reviewer workflow ---------------------------------------------------------------------------
def test_review_needs_a_declared_reviewer_and_keeps_history(client, signup, session):
    r = signup("rev")
    item = client.get("/review/queue?type=holding&judgment=maula-bux-1969", headers=r).json()["items"][0]
    body = {"target_type": "holding", "target_id": item["target_id"], "verdict": "approved", "note": "Matches p. 933."}
    assert client.post("/review", json=body, headers=r).status_code == 403            # no declaration yet
    assert client.get("/review/queue").status_code == 401
    d = client.put("/review/declaration", json={"declaration": "Advocate (self-declared for this test)"}, headers=r).json()
    assert "has not been verified by NewGenJudge" in d["note"]
    first = client.post("/review", json=body, headers=r).json()
    assert first["declared_qualification"].startswith("Advocate") and "self-declared" in first["qualification_note"]
    assert session.get(JudgmentHolding, int(item["target_id"])).review_status == "reviewer_approved"
    assert client.post("/review", json={**body, "verdict": "corrected"}, headers=r).status_code == 422   # correction text required
    second = client.post("/review", json={**body, "verdict": "disputed", "note": "This is counsel's submission, not a holding."}, headers=r).json()
    assert second["supersedes_id"] == first["id"]
    session.expire_all()
    assert session.get(JudgmentHolding, int(item["target_id"])).review_status == "reviewer_disputed"
    hist = client.get(f"/review/history/holding/{item['target_id']}", headers=r).json()
    assert [h["verdict"] for h in hist] == ["approved", "disputed"]
    packet = client.get("/review/export", headers=r).json()
    assert packet["count"] >= 2 and "not a certification" in packet["note"]
    assert client.post("/review", json={**body, "target_id": "99999999"}, headers=r).status_code == 404
    assert client.post("/review", json={**body, "verdict": "blessed"}, headers=r).status_code == 422
    # restore for other tests
    client.post("/review", json={**body, "verdict": "needs_more_work"}, headers=r)


def test_paragraph_rows_exist_for_numbered_judgments_only(session):
    numbered = {jid for (jid,) in session.execute(select(JudgmentParagraph.judgment_id).distinct())}
    assert J(session, "vidya-drolia-2020").id in numbered and J(session, "fateh-chand-1963").id not in numbered


# ---- citation verification levels ----------------------------------------------------------------
def test_citation_levels_are_separate_questions(session):
    from ngj.debate_engine import levels
    said = "Compensation for loss or damage caused by breach of contract arising naturally in the usual course of things."
    s73 = levels.statute(session, "contract-act-1872", "73", said, date(2026, 3, 15))
    assert s73 == {**s73, "exists": True, "text_matches": None, "supports_proposition": True, "legally_applicable": True, "professionally_reviewed": False}
    off_topic = levels.statute(session, "contract-act-1872", "73", "The tenant vacated the flat and the landlord repainted it.", date(2026, 3, 15))
    assert off_topic["exists"] and off_topic["supports_proposition"] is False            # exists, but does not support the point
    old = levels.statute(session, "specific-relief-act-1963", "10", "Specific performance of a contract shall be enforced by the court.", date(2017, 5, 1))
    assert old["supports_proposition"] and old["legally_applicable"] is False            # supports, but that text was not in force then
    assert "wording in force on that date is not in the corpus" in old["applicability_note"]
    staged = levels.statute(session, "consumer-protection-act-2019", "69", "limitation period of two years for a complaint", date(2021, 1, 1))
    assert staged["legally_applicable"] is None                                          # commencement unverified: not determined
    assert levels.statute(session, "contract-act-1872", "999", said, None) == {"exists": False}
    j = levels.judgment(session, {"key": "maula-bux-1969", "scr_page": 934}, "the party claiming compensation must prove the loss suffered", "Tamil Nadu", None)
    assert j["exists"] and j["supports_proposition"] and j["legally_applicable"] and j["authority"] == "binding" and j["text_matches"] is None
    later = levels.judgment(session, {"key": "kailash-nath-2015"}, "forfeiture of earnest money", None, date(1969, 8, 19))
    assert later["legally_applicable"] is False                                          # decided after the date in question
    s = levels.summarise([s73, off_topic, old, staged])
    assert s["exists"]["yes"] == 4 and s["supports_proposition"] == {"yes": 3, "no": 1, "not_determined": 0}
    assert s["legally_applicable"] == {"yes": 2, "no": 1, "not_determined": 1} and s["professionally_reviewed"]["yes"] == 0


def test_manual_import_is_unverified_authority_until_reviewed(session, tmp_path):
    import shutil
    import sys

    from ngj.legal_engine.loader import LEGAL_DATA
    from ngj.precedent_engine.corpus import load_judgments
    sys.path.insert(0, "scripts")
    from fpdf import FPDF
    from import_judgment import import_pdf
    (tmp_path / "manifests").mkdir()
    shutil.copy(LEGAL_DATA / "manifests/judgments-hc.lock.json", tmp_path / "manifests/judgments-hc.lock.json")   # for duplicate detection
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for n, text in enumerate(("The complainant booked a flat and paid the full price under the builder buyer agreement.",
                              "The builder delayed possession by three years without any explanation that the agreement allows.",
                              "Deficiency in service within the meaning of the Consumer Protection Act is made out on these facts.",
                              "Refund of the amount paid with interest is the appropriate relief in the circumstances.",
                              "Costs of the complaint are awarded to the complainant.",
                              "The complaint is disposed of in these terms and the file is consigned to the record room."), 1):
        pdf.multi_cell(0, 5, f"{n}. {text}", new_x="LMARGIN", new_y="NEXT")
    data = bytes(pdf.output())
    kw = {"court": "National Consumer Disputes Redressal Commission", "title": "Complainant v. Builder", "decided": "2022-03-14",
              "case_number": "CC/123/2019", "obtained_from": "downloaded by hand from the Commission's site"}
    key = import_pdf(data, root=tmp_path, **kw)
    assert key == "manual-cc-123-2019-2022-03-14"
    with pytest.raises(ValueError, match="already in the corpus"):
        import_pdf(data, root=tmp_path, **kw)
    with pytest.raises(ValueError, match="not a PDF"):
        import_pdf(b"MZ not a pdf", root=tmp_path, **kw)
    (tmp_path / "manifests/judgments-hc.lock.json").unlink()
    assert load_judgments(session, tmp_path) == 1
    j = J(session, key)
    assert j.verification_status == "manual_import_unreviewed" and [p.number for p in j.paragraphs][:3] == ["1", "2", "3"]
    a = authority.classify(j, "Tamil Nadu", session)
    assert a.status == "unverified" and a.requires_review                    # searchable, but not relied on as authority
    session.delete(j)
    session.commit()
