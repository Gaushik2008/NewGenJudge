"""Build a labelled retrieval set from the corpus itself, using labels nobody on this project wrote.

    uv run python benchmarks/retrieval/build_dataset.py

Statute task: the official reporter's headnote of a Supreme Court report names the provisions the
case turned on ("Contract Act, 1872 – s. 74"). Query = the headnote's narrative of the facts with
Act names and section numbers removed; relevant = those provisions (when in the corpus).
Judgment task: a report cites earlier cases. Query = the same narrative; relevant = the earlier
corpus judgments it cites (decided before it); the report itself is excluded from retrieval.

These labels are proxies: a provision named in a headnote is relevant, but other provisions may be
too; a cited case is relevant, but uncited ones may be as well. Recall against them is a lower
bound on usefulness, not a full relevance judgement.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.citations import resolve_act
from ngj.legal_engine.models import Act, Provision
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentLink
from ngj.replay.candidates import build
from ngj.shared.db import SessionLocal

_ACT = re.compile(r"((?:[A-Z][A-Za-z()&]+\s+){1,7}?(?:Act|Code|Adhiniyam)(?:,\s*\d{4})?)\s*[–—:,-]{0,3}\s*((?:ss?\.|[Ss]ections?)\s*[\dA-Z, and()]+)")
_STRIP = re.compile(r"(?:[A-Z][A-Za-z()&]+\s+){1,7}?(?:Act|Code|Adhiniyam)(?:,\s*\d{4})?|\b(?:ss?\.|[Ss]ections?|Order|Rule|Art\.?|Article)\s*[\dIVXLA-Z(),. and]+")


def main() -> None:
    out = []
    with SessionLocal() as s:
        provisions = {(k, n) for k, n in s.execute(select(Act.key, Provision.number).join(Provision.act))}
        for j in s.scalars(select(Judgment).where(Judgment.court.like("%Supreme Court%")).order_by(Judgment.key)):
            cand = build(s, j)
            summary = s.scalar(select(JudgmentHolding).where(JudgmentHolding.judgment_id == j.id, JudgmentHolding.kind == "reporter_headnote_summary"))
            if cand is None or summary is None or cand["characters"] < 500:
                continue
            query = re.sub(r"\s+", " ", _STRIP.sub(" ", cand["facts"]))[:1500]
            statutes = set()
            for m in _ACT.finditer(summary.text[:2500]):
                act = resolve_act(s, m.group(1).strip())
                if act is None:
                    continue
                for n in re.findall(r"\d+[A-Z]{0,2}", m.group(2)):
                    if (act.key, n) in provisions:
                        statutes.add(f"{act.key}:{n}")
            cited = sorted({c.key for (c,) in s.execute(select(Judgment).join(JudgmentLink, JudgmentLink.cited_id == Judgment.id).where(
                JudgmentLink.citing_id == j.id)) if c.decision_date < j.decision_date and c.id != j.id})
            if statutes or cited:
                out.append({"id": j.key, "decided": j.decision_date.isoformat(), "query": query,
                            "relevant_provisions": sorted(statutes), "relevant_judgments": cited})
    path = Path("benchmarks/retrieval/queries.jsonl")
    path.write_text("\n".join(json.dumps(r) for r in out) + "\n")
    print(len(out), "queries;", sum(bool(r["relevant_provisions"]) for r in out), "with provisions (", sum(len(r["relevant_provisions"]) for r in out),
          "labels );", sum(bool(r["relevant_judgments"]) for r in out), "with cited corpus judgments (", sum(len(r["relevant_judgments"]) for r in out), "labels )")


if __name__ == "__main__":
    main()
