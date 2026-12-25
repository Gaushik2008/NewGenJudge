"""Order the replay candidates for human review and write benchmarks/results/replay_review_queue.json.

    uv run python scripts/replay_review_queue.py

Nothing here approves anything. Each candidate gets the automatic checks it passes (engineering
validation) and a place in the queue; approval is a reviewer's act (POST /review with every check
in ngj_api.review.REPLAY_CHECKS confirmed). Order: candidates that pass every automatic check
first, then by how much of the dispute type is still unrepresented, then by length of the facts
(longer narratives leave less to guess). Dispute type is read from the legal issue lexicon.
"""
import json
import sys
from collections import Counter
from pathlib import Path

for p in ("packages", "apps/api"):
    sys.path.insert(0, p)
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.debate_engine.models import Proceeding
from ngj.legal_engine.search import issues
from ngj.replay.candidates import all_candidates
from ngj.shared.db import SessionLocal
from ngj_api.review import REPLAY_CHECKS

TYPES = {"consumer": ("consumer", "product liability", "builder"), "rental": ("lease", "tenancy"),
         "property": ("sale of immovable", "specific performance", "registration", "mortgage", "gift", "lis pendens", "part performance", "co-owner", "possession"),
         "payment": ("interest", "guarantee", "unpaid seller", "delayed payment", "acknowledgment"),
         "contract": ("contract", "damages", "liquidated", "frustration", "novation", "quasi", "time as essence", "arbitra")}


def dispute_type(facts: str) -> str:
    for name, _ in issues(facts):
        for kind, cues in TYPES.items():
            if any(c in name for c in cues):
                return kind
    return "other"


def main() -> None:
    with SessionLocal() as s:
        cands = all_candidates(s)
        replayed = Counter(p.options.get("replay_key") for p in s.scalars(select(Proceeding).where(Proceeding.kind == "replay"))
                           if p.status == "completed" and p.provider != "mock")
    rows = []
    for c in cands:
        auto = {"no_identifying_or_outcome_words": c["leakage_report"]["clean"], "facts_at_least_1200_characters": c["characters"] >= 1200,
                "reporter_holdings_available_for_comparison": c["hidden_until_reveal"]["holdings"]}
        rows.append({"key": c["key"], "decided": c["decision_date"], "dispute_type": dispute_type(c["facts"]), "characters": c["characters"],
                     "automatic_checks": auto, "engineering_validated": all(auto.values()),
                     "review_status": c["review_status"], "independently_reviewed": c["usable_for_evaluation"],
                     "real_model_replays": replayed.get(c["key"], 0)})
    seen: Counter = Counter()
    queue = []
    for r in sorted(rows, key=lambda r: (not r["engineering_validated"], -r["characters"])):
        r["type_rank"] = seen[r["dispute_type"]] = seen[r["dispute_type"]] + 1
        queue.append(r)
    queue.sort(key=lambda r: (not r["engineering_validated"], r["dispute_type"] == "other", r["type_rank"], -r["characters"]))
    for n, r in enumerate(queue, 1):
        r["priority"] = n
    out = {"note": "Candidates prepared by rule from reporter headnotes. Unreviewed candidates are exploratory demonstrations, not evaluation cases.",
           "reviewer_must_confirm": list(REPLAY_CHECKS),
           "counts": {"candidates": len(queue), "engineering_validated": sum(r["engineering_validated"] for r in queue),
                      "independently_reviewed": sum(r["independently_reviewed"] for r in queue),
                      "with_real_model_replay": sum(bool(r["real_model_replays"]) for r in queue),
                      "by_dispute_type": dict(Counter(r["dispute_type"] for r in queue))},
           "queue": queue}
    Path("benchmarks/results/replay_review_queue.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["counts"], indent=1))
    for r in queue[:10]:
        print(r["priority"], r["key"], r["dispute_type"], r["characters"])


if __name__ == "__main__":
    main()
