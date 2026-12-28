"""Candidate authorities for each rule template, from the verified judgment corpus only.   uv run python scripts/gen_rule_authorities.py

For every provision a template cites, the judgments whose reporter headnote or numbered paragraphs name that section of
that Act. For each: court, bench, date, the hierarchy class the precedent engine gives it, what later corpus judgments
did with it, the reporter's holdings that name the section (candidate ratio: the reporter's words, not ours), and the
paragraphs that name it with the role their cue phrases suggest (party's submission, the Court's finding, a separate
opinion, or unclassified). No model is used and nothing is written that is not in the corpus. Everything is a
CANDIDATE for a lawyer: whether a passage is ratio or obiter, and whether the case applies to a template, is not decided
here. Writes legal_data/rules/authorities-v1.json.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.precedent_engine import authority
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentPage, JudgmentParagraph
from ngj.precedent_engine.structure import passage_role
from ngj.shared.db import SessionLocal
from ngj.symbolic import engine as E

ACT_WORDS = {"contract-act-1872": r"contract act", "sale-of-goods-act-1930": r"sale of goods", "consumer-protection-act-2019": r"consumer protection act,? 2019",
             "tn-tenancy-act-2017": r"tamil nadu regulation of rights and responsibilities of landlords and tenants"}
PER_PROVISION, PER_CASE = 3, 3
OBITER = re.compile(r"\b(we (?:need not|do not propose to|express no opinion|refrain from)|it is (?:not necessary|unnecessary) (?:for us )?to (?:decide|consider|go into)|"
                    r"left open|in passing|obiter|without expressing any opinion)\b", re.IGNORECASE)


def main() -> None:
    lib = max((json.loads(f.read_text()) for f in E.RULES_DIR.glob("civil-rules-*.json")), key=lambda x: x["version"])
    s = SessionLocal()
    judgments = {j.id: j for j in s.scalars(select(Judgment))}
    holdings, paras = {}, {}
    for h in s.scalars(select(JudgmentHolding)):
        holdings.setdefault(h.judgment_id, []).append(h)
    for p in s.scalars(select(JudgmentParagraph)):
        paras.setdefault(p.judgment_id, []).append(p)
    pages = {}
    for p in s.scalars(select(JudgmentPage)):
        pages.setdefault(p.judgment_id, []).append(p)
    out = {"library_version": lib["version"], "status": "PROVISIONAL candidates found by matching section numbers in the corpus. Not reviewed by a lawyer. "
           "A case listed here names the section; whether it states a rule that applies to the template is for the reviewer.",
           "corpus": {"judgments": len(judgments), "with_numbered_paragraphs": len(paras), "with_reporter_headnote": len(holdings)}, "rules": {}}
    for r in lib["rules"]:
        entry = {}
        for p in r["provisions"]:
            act = ACT_WORDS.get(p["act_key"])
            if not act:
                continue
            n = re.escape(p["number"])
            # "s. 74", "ss. 73 and 74", "Sections 55, 73 & 74", either side of the Act's name (the first version missed lists)
            sec = rf"(?:sections?|secs?\.|ss?\.)\s*(?:\d+[A-Z]?(?:\s*,\s*|\s+and\s+|\s+to\s+|\s*&\s*))*{n}\b(?![\d(])"
            near = re.compile(rf"(?:{sec}.{{0,250}}{act}|{act}.{{0,120}}{sec})", re.IGNORECASE | re.DOTALL)
            found = []
            for jid, j in judgments.items():
                hs = [h for h in holdings.get(jid, []) if near.search(h.text)]
                ps = [x for x in paras.get(jid, []) if near.search(x.text)]
                pg = [x.scr_page for x in pages.get(jid, []) if near.search(x.text)]
                if hs or ps or pg:
                    found.append((bool(hs), j.court == "Supreme Court of India", j.bench_strength or 0, j.decision_date, j, hs, ps, pg))
            found.sort(key=lambda t: t[:4], reverse=True)       # named in a headnote holding, Supreme Court, larger bench, later
            cases = []
            for *_, j, hs, ps, pg in found[:PER_PROVISION]:
                every = paras.get(j.id, [])
                role = lambda kind, every=every, j=j: [{"paragraph": x.number, "page": x.page, "passage_id": f"{j.key}#{x.number}", "text": x.text[:400]}
                                                  for x in every if passage_role(x.text) == kind][:PER_CASE]
                summary = [h for h in holdings.get(j.id, []) if h.kind == "reporter_headnote_summary"]
                tr = authority.treatment_of(s, j)
                cases.append({
                    "key": j.key, "title": j.title, "citation": j.citation, "neutral_citation": j.neutral_citation, "court": j.court,
                    "decided": j.decision_date.isoformat(), "bench_strength": j.bench_strength, "verification_status": j.verification_status,
                    "authority": authority.classify(j, None, s).dict(),
                    "subsequent_treatment": {"status": tr["status"], "coverage": tr["coverage"],
                                             "notes": [{k: n[k] for k in ("by", "by_citation", "decided", "treatment", "review_status")} for n in tr["notes"][:5]]},
                    "candidate_ratio_from_reporter_headnote": [{"text": h.text[:700], "report_pages": h.report_pages, "kind": h.kind, "review_status": h.review_status} for h in hs[:PER_CASE]],
                    "paragraphs_naming_the_section": [{"paragraph": x.number, "page": x.page, "passage_id": f"{j.key}#{x.number}", "role_by_cue_phrase": passage_role(x.text),
                                                       "text": x.text[:500]} for x in ps[:PER_CASE]],
                    "pages_naming_the_section": pg[:8],
                    "structure": {
                        "status": "PROVISIONAL machine classification by cue phrase and layout; not reviewed; not a statement of what the case decides",
                        "reporter_headnote": {"note": "the reporter's summary, not the Court's words", "facts_and_issues_as_summarised": [h.text[:900] for h in summary[:1]],
                                              "holdings_as_summarised": len([h for h in holdings.get(j.id, []) if h.kind == "reporter_headnote_holding"])},
                        "parties_submissions": role("party_submission"), "judicial_findings": role("judicial_finding"),
                        "separate_opinions": role("separate_or_dissenting_opinion"),
                        "candidate_obiter": [{"paragraph": x.number, "page": x.page, "passage_id": f"{j.key}#{x.number}", "text": x.text[:400]} for x in every if OBITER.search(x.text)][:PER_CASE],
                        "final_disposition": j.disposal_nature or "not recorded in the official metadata",
                        "material_facts_and_legal_issues": "taken only from the reporter's summary above; the judgment's own statement of facts is not separated",
                        "applicable_exceptions": "not extracted"},
                    "ratio_or_obiter": "candidate ratio = the reporter's holdings naming the section; candidate obiter = paragraphs with a cue phrase; both for the reviewer",
                })
            entry[f"{p['act_key']}:{p['number']}"] = {"judgments_naming_it": len(found), "supreme_court": sum(1 for t in found if t[1]),
                                                      "high_court": sum(1 for t in found if not t[1]), "consumer_commission": 0, "candidates": cases}
        out["rules"][r["id"]] = {"version": r["version"], "title": r["title"], "provisions": entry}
    Path("legal_data/rules/authorities-v1.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    text = lambda pat: sum(1 for ps in pages.values() if re.search(pat, " ".join(x.text for x in ps), re.IGNORECASE))
    md = ["# Precedent coverage matrix", "", "Written by `scripts/gen_rule_authorities.py`; do not edit by hand. Everything here is provisional and unreviewed.", "",
          "## Why so few sections are covered", "",
          (f"The corpus holds {len(judgments)} judgments: {sum(1 for j in judgments.values() if j.court == 'Supreme Court of India')} of the Supreme Court and "
           f"{sum(1 for j in judgments.values() if j.court != 'Supreme Court of India')} of the Madras High Court; no consumer commission decision. Three causes were separated:"), "",
          (f"1. **Missing authorities (the main cause).** {text('contract act')} judgments mention the Contract Act at all, {text(r'sale of goods act')} the Sale of Goods Act, "
           f"{text(r'[^a-z](surety|guarantor)[^a-z]')} a surety or guarantor, {text(r'consumer protection act,? 2019')} the Consumer Protection Act 2019 (against "
           f"{text(r'consumer protection act,? 1986')} for the 1986 Act it replaced). The corpus was selected by broad civil topics, not by the provisions the rule templates cite. "
           "The judgments under the 1986 Act may bear on the consumer template, but which of its sections correspond to the 2019 Act's is a question for a lawyer and is not mapped."),
          ("2. **Citation extraction (a real but small cause).** The first matcher required \"section N\" next to the Act's name and missed lists such as \"ss. 73 and 74\" and "
           "mentions outside numbered paragraphs. The matcher now reads lists and searches every page; the counts below are with it."),
          "3. **Indexing.** No fault found: every judgment has its pages; 487 have numbered paragraphs and 497 a reporter's headnote. Older reports have no paragraph numbers, so their provenance is by page.", "",
          ("A targeted crawl of the official e-SCR reports (300 reports of 2017 examined with a filter for guarantee, surety, agency and sale of goods) found none centred on those "
           "provisions. Filling the gap needs named leading authorities chosen by a lawyer; `scripts/expand_sc_corpus.py --require` and `scripts/import_judgment.py` can then ingest them "
           "from official sources. No authority has been added from memory, and none is invented."), "",
          "## Matrix", ""]
    for r in lib["rules"]:
        v = out["rules"][r["id"]]["provisions"]
        md += [f"### {r['id']} v{r['version']}: {r['title']}", "", "| | |", "|---|---|",
               "| Elements (burden) | " + "; ".join(f"{x['id']} ({x['burden']})" for x in [*r.get("any_of", []), *r.get("elements", [])]) + " |",
               "| Defences and answers (burden) | " + ("; ".join(f"{x['id']} ({x['burden']})" for x in [*r.get("answers", []), *r.get("defences", [])]) or "none") + " |",
               "| Exceptions not decided by the template | " + "; ".join(r.get("not_formalised", [])) + " |", "",
               "| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |", "|---|---:|---:|---:|---|---|---|"]
        for prov, e in v.items():
            c = e["candidates"]
            where = "; ".join(f"{x['key']} " + (", ".join("para " + q["paragraph"] for q in x["paragraphs_naming_the_section"]) or ", ".join(f"p. {q}" for q in x["pages_naming_the_section"][:3])) for x in c) or "none"
            treat = "; ".join(sorted({x["subsequent_treatment"]["status"].replace("_", " ") for x in c})) or "none"
            gap = "no authority held" if not e["judgments_naming_it"] else "no High Court authority" if not e["high_court"] else ""
            if "consumer" in prov:
                gap = (gap + "; " if gap else "") + "no consumer commission decision held"
            md.append(f"| {prov} | {e['supreme_court']} | {e['high_court']} | 0 | {where} | {treat} | {gap or 'ratio and obiter unclassified'} |")
        md.append("")
    md += ["## What the structure of each candidate contains", "",
           ("For each candidate judgment `legal_data/rules/authorities-v1.json` holds, with paragraph or page: the reporter's headnote (kept apart, as the reporter's words), "
            "paragraphs that report a party's submission, paragraphs that state a finding, separate or dissenting opinions, candidate obiter (cue phrases such as "
            "\"we need not decide\"), the final disposition from the official metadata, hierarchy and later treatment. These are cue-phrase classifications: most "
            "paragraphs carry no cue and are left unclassified. Material facts and legal issues are available only as the reporter summarised them. "
            "Nothing here is treated by the system as binding law, and no candidate is applied by the rule evaluation."), ""]
    Path("docs/PRECEDENT_COVERAGE.md").write_text("\n".join(md))
    for rid, v in out["rules"].items():
        print(rid, {k: x["judgments_naming_it"] for k, x in v["provisions"].items()})


if __name__ == "__main__":
    main()
