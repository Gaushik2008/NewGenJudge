"""Build a labelled retrieval set from the corpus itself, using labels nobody on this project wrote.

    uv run python benchmarks/retrieval/build_dataset.py

Statute task: the official reporter's headnote of a Supreme Court report names the provisions the
case turned on ("Contract Act, 1872 – s. 74"). Query = the headnote's narrative of the facts with
Act names and section numbers removed; relevant = those provisions (when in the corpus).
Judgment task: a report cites earlier cases. Query = the same narrative; relevant = the earlier
corpus judgments it cites (decided before it); the report itself is excluded from retrieval.

Version 2 (this file): v1 read sub-section numbers as sections ("s. 17(1)" gave sections 17 and
1), which put "Short title" and "Definitions" among the relevant provisions; brackets are now
dropped first. Labels are also read from the whole headnote and its holdings, in both orders
("Contract Act - s. 74" and "s. 74 of the Contract Act"), so more reports qualify.

Two files are written. queries-dev.jsonl is for tuning: the 50 v1 queries (read one by one while
the ranker was changed) and half of the new ones. queries-frozen.jsonl is the other half, chosen
by a hash of the report key; nobody reads its queries or tunes against it, and it is scored only
to report a result. queries.jsonl (v1) is kept unchanged so earlier reports can be reproduced.

These labels are proxies: a provision named in a headnote is relevant, but other provisions may be
too; a cited case is relevant, but uncited ones may be as well. Recall against them is a lower
bound on usefulness, not a full relevance judgement.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.citations import extract, resolve_act
from ngj.legal_engine.models import Act, Provision
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentLink, JudgmentParagraph
from ngj.replay.candidates import IDENTIFIERS, build
from ngj.shared.db import SessionLocal

_ACT = re.compile(r"((?:[A-Z][A-Za-z()&]+\s+){1,7}?(?:Act|Code|Adhiniyam)(?:,\s*\d{4})?)\s*[–—:,-]{0,3}\s*((?:ss?\.|[Ss]ections?)\s*[\dA-Z, and()]+)")
_STRIP = re.compile(r"(?:[A-Z][A-Za-z()&]+\s+){1,7}?(?:Act|Code|Adhiniyam)(?:,\s*\d{4})?|\b(?:ss?\.|[Ss]ections?|Order|Rule|Art\.?|Article)\s*[\dIVXLA-Z(),. and]+")


def main() -> None:
    out, openings, coverage = [], [], Counter()
    with SessionLocal() as s:
        provisions = {(k, n) for k, n in s.execute(select(Act.key, Provision.number).join(Provision.act))}
        for j in s.scalars(select(Judgment).where(Judgment.court.like("%Supreme Court%")).order_by(Judgment.key)):
            cand = build(s, j)
            summary = s.scalar(select(JudgmentHolding).where(JudgmentHolding.judgment_id == j.id, JudgmentHolding.kind == "reporter_headnote_summary"))
            cited = sorted({c.key for (c,) in s.execute(select(Judgment).join(JudgmentLink, JudgmentLink.cited_id == Judgment.id).where(
                JudgmentLink.citing_id == j.id)) if c.decision_date < j.decision_date and c.id != j.id})
            if cand is None or summary is None or cand["characters"] < 500:
                # No usable headnote narrative. If the report cites earlier corpus judgments it still makes a judgment
                # query: the opening numbered paragraphs, without any sentence that names or cites a case.
                opening = " ".join(s.scalars(select(JudgmentParagraph.text).where(JudgmentParagraph.judgment_id == j.id)
                                             .order_by(JudgmentParagraph.ordinal).limit(6)))
                kept = [x for x in re.split(r"(?<=[.;])\s+", opening) if not re.search(r"\bv(?:s|ersus)?\.?\s|\bAIR\b|\bSCC\b|\bSCR\b", x)]
                query = re.sub(r"\s+", " ", IDENTIFIERS.sub(" ", " ".join(kept)))[:1500]
                if cited and len(query) >= 500:
                    openings.append({"id": j.key, "decided": j.decision_date.isoformat(), "query": query, "query_source": "judgment_opening",
                                     "relevant_provisions": [], "relevant_judgments": cited})
                continue
            query = re.sub(r"\s+", " ", _STRIP.sub(" ", cand["facts"]))[:1500]
            statutes = set()
            holdings = " ".join(s.scalars(select(JudgmentHolding.text).where(
                JudgmentHolding.judgment_id == j.id, JudgmentHolding.kind == "reporter_headnote_holding")))
            named = [(m.group(1).strip(), re.findall(r"\d+[A-Z]{0,2}", re.sub(r"\([^)]*\)", " ", m.group(2)))) for m in _ACT.finditer(summary.text)]
            named += [(c.act_key, [c.number]) for c in extract(summary.text + " " + holdings) if c.kind == "statute"]
            for name, numbers in named:
                act = resolve_act(s, name)
                coverage["named in a headnote"] += len(numbers)
                if act is None or act.key == "constitution-of-india":
                    coverage["Act not in the corpus (or the Constitution, never auto-retrieved)"] += len(numbers)
                    continue
                coverage["Act in the corpus, section not"] += sum((act.key, n) not in provisions for n in numbers)
                statutes |= {f"{act.key}:{n}" for n in numbers if (act.key, n) in provisions}
            if statutes or cited:
                out.append({"id": j.key, "decided": j.decision_date.isoformat(), "query": query,
                            "relevant_provisions": sorted(statutes), "relevant_judgments": cited})
    # Corpus coverage is a separate question from ranking: these labels could never be retrieved and are not in the query sets.
    Path("benchmarks/results/retrieval-coverage.json").write_text(json.dumps(dict(coverage), indent=1))
    print("coverage of headnote-named provisions:", dict(coverage))
    v1 = {json.loads(line)["id"] for line in Path("benchmarks/retrieval/queries.jsonl").read_text().splitlines()}
    frozen = [r for r in out if r["id"] not in v1 and hashlib.sha256(r["id"].encode()).digest()[0] % 2 == 0]
    dev = [r for r in out if r not in frozen]
    frozen += openings
    for name, rows in (("dev", dev), ("frozen", frozen)):
        Path(f"benchmarks/retrieval/queries-{name}.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        print(name, len(rows), "queries;", sum(bool(r["relevant_provisions"]) for r in rows), "with provisions (",
              sum(len(r["relevant_provisions"]) for r in rows), "labels );", sum(bool(r["relevant_judgments"]) for r in rows),
              "with cited corpus judgments (", sum(len(r["relevant_judgments"]) for r in rows), "labels )")

if __name__ == "__main__":
    main()
