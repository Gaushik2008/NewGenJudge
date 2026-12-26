"""Symbolic mode on judge cases: the rule evaluation alone, and the result after the independent judge's review.

    uv run python benchmarks/symbolic_score.py <label> <run.db> [more.db ...]

Reads stored runs; no model is called. "Rules alone" is the state the rule evaluation would give from the checked
readings; it is recorded for comparison and is not what the mode outputs. Appends to benchmarks/results/symbolic.json.
"""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "benchmarks")
from judge_recompute import score


def main() -> None:
    label, paths = sys.argv[1], sys.argv[2:]
    cases = {json.loads(f.read_text())["case"]["title"]: (f.stem, json.loads(f.read_text())["expected"]["direction"])
             for d in ("benchmarks/judge_cases", "benchmarks/judge_cases_v2") for f in Path(d).glob("*.json")}
    last = {}
    for path in paths:
        for title, state, tokens in sqlite3.connect(path).execute(
                "select c.title, p.state, p.tokens_used from proceedings p join cases c on c.id = p.case_id where p.status = 'completed' order by p.rowid"):
            last[title] = (json.loads(state), tokens)
    rows = []
    for title, (st, tokens) in last.items():
        name, want = cases[title]
        f = st["assessment"]["findings"][0]
        s = f["symbolic"]
        rows.append({"case": name, "expected": want, "rule": s["rule"], "rules_alone": score(want, [s["evaluation"]["state"]]),
                     "after_judge_review": score(want, [f["state"]]), "judge_said": s["judge_state"], "agreement": s["agreement"],
                     "resolution_steps": [x["action"] for x in s["resolution_steps"]], "tokens": tokens})
    out = {"label": label, "databases": [Path(p).name for p in paths], "cases": sorted(rows, key=lambda r: r["case"]),
           "rules_alone": dict(Counter(r["rules_alone"] for r in rows)), "after_judge_review": dict(Counter(r["after_judge_review"] for r in rows)),
           "judge_said": dict(Counter(r["judge_said"] for r in rows)), "mean_tokens": round(sum(r["tokens"] for r in rows) / len(rows))}
    path = Path("benchmarks/results/symbolic.json")
    runs = [r for r in (json.loads(path.read_text()) if path.exists() else []) if r["label"] != label] + [out]
    path.write_text(json.dumps(runs, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "cases"}, indent=1))


if __name__ == "__main__":
    main()
