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
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentParagraph
from ngj.precedent_engine.structure import passage_role
from ngj.shared.db import SessionLocal
from ngj.symbolic import engine as E

ACT_WORDS = {"contract-act-1872": r"contract act", "sale-of-goods-act-1930": r"sale of goods", "consumer-protection-act-2019": r"consumer protection act,? 2019",
             "tn-tenancy-act-2017": r"tamil nadu regulation of rights and responsibilities of landlords and tenants"}
PER_PROVISION, PER_CASE = 3, 3


def main() -> None:
    lib = max((json.loads(f.read_text()) for f in E.RULES_DIR.glob("civil-rules-*.json")), key=lambda x: x["version"])
    s = SessionLocal()
    judgments = {j.id: j for j in s.scalars(select(Judgment))}
    holdings, paras = {}, {}
    for h in s.scalars(select(JudgmentHolding)):
        holdings.setdefault(h.judgment_id, []).append(h)
    for p in s.scalars(select(JudgmentParagraph)):
        paras.setdefault(p.judgment_id, []).append(p)
    out = {"library_version": lib["version"], "status": "PROVISIONAL candidates found by matching section numbers in the corpus. Not reviewed by a lawyer. "
           "A case listed here names the section; whether it states a rule that applies to the template is for the reviewer.",
           "corpus": {"judgments": len(judgments), "with_numbered_paragraphs": len(paras), "with_reporter_headnote": len(holdings)}, "rules": {}}
    for r in lib["rules"]:
        entry = {}
        for p in r["provisions"]:
            act = ACT_WORDS.get(p["act_key"])
            if not act:
                continue
            sec = re.compile(rf"\b(?:section|sec\.|s\.)\s*{re.escape(p['number'])}\b(?!\s*\()", re.IGNORECASE)
            near = re.compile(rf"(?:{sec.pattern}.{{0,160}}{act}|{act}.{{0,160}}{sec.pattern})", re.IGNORECASE | re.DOTALL)
            found = []
            for jid, j in judgments.items():
                hs = [h for h in holdings.get(jid, []) if near.search(h.text)]
                ps = [x for x in paras.get(jid, []) if near.search(x.text)]
                if hs or ps:
                    found.append((bool(hs), j.court == "Supreme Court of India", j.bench_strength or 0, j.decision_date, j, hs, ps))
            found.sort(key=lambda t: t[:4], reverse=True)       # named in a headnote holding, Supreme Court, larger bench, later
            cases = []
            for *_, j, hs, ps in found[:PER_PROVISION]:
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
                    "ratio_or_obiter": "not classified: for the reviewer", "material_facts": "not extracted: read the report",
                })
            entry[f"{p['act_key']}:{p['number']}"] = {"judgments_naming_it": len(found), "candidates": cases}
        out["rules"][r["id"]] = {"version": r["version"], "title": r["title"], "provisions": entry}
    Path("legal_data/rules/authorities-v1.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for rid, v in out["rules"].items():
        print(rid, {k: x["judgments_naming_it"] for k, x in v["provisions"].items()})


if __name__ == "__main__":
    main()
