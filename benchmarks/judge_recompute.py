"""Judge cases as the model answered them, and the same answers under the abstention safeguard.

    uv run python benchmarks/judge_recompute.py var/q-judge-new3.db var/q-judge-new4.db

No model is called. For each finding the database holds what the model said (`model_state`) and
what the run reported (`state`). The run of commit 3b1b459 let the element table turn an
abstention into a finding; the safeguard added afterwards forbids that. "Recomputed" applies only
that one rule to the stored output: where the model abstained and the table made a finding, the
abstention stands. Runs made after the safeguard was added already obey it, so their two columns agree. Nothing else is changed, so the difference between the two columns is
post-processing, not a better model. Writes benchmarks/results/judge_recomputed.json.
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, "benchmarks")
SIDES = ("a_better_supported", "b_better_supported", "both_partially_supported")


def score(expected: str, states: list[str]) -> str:
    a, b, both = "a_better_supported" in states, "b_better_supported" in states, "both_partially_supported" in states
    if expected in ("A", "B"):
        mine, other = (a, b) if expected == "A" else (b, a)
        return "wrong_side" if other and not mine else "correct" if mine and not other else \
            "mixed" if mine and other else "partly" if both else "unnecessary_abstention"
    if expected == "both":
        return "correct" if both or (a and b) else "one_sided" if a or b else "unnecessary_abstention"
    return "over_reach" if a or b or both else "correct_abstention"


KIND = {"correct": "correct finding", "correct_abstention": "justified abstention", "unnecessary_abstention": "unnecessary abstention",
        "wrong_side": "incorrect finding", "over_reach": "incorrect finding", "mixed": "incorrect finding (a finding for each side)",
        "one_sided": "incorrect finding (one side only)", "partly": "partly correct (both partly supported where one side was stronger)"}


def main() -> None:
    rows = [r for path in sys.argv[1:] for r in sqlite3.connect(path).execute(      # several databases: a run resumed in a new one
        "select c.title, p.state, p.tokens_used from proceedings p join cases c on c.id = p.case_id "
        "where p.status = 'completed' order by p.rowid").fetchall()]
    expected = {json.loads(f.read_text())["case"]["title"]: (f.stem, json.loads(f.read_text())["expected"]["direction"])
                for f in Path("benchmarks/judge_cases").glob("*.json")}
    out = []
    for title, state, tokens in rows:
        name, want = expected[title]
        findings = json.loads(state)["assessment"]["findings"]
        as_run = [f["state"] for f in findings]
        as_model = [f.get("model_state", f["state"]) for f in findings]
        safe = [m if s in SIDES and m not in SIDES else s for s, m in zip(as_run, as_model, strict=True)]
        out.append({"case": name, "expected": want, "tokens": tokens,
                    "model_labels": as_model, "model_labels_verdict": score(want, as_model),
                    "as_run": as_run, "as_run_verdict": score(want, as_run),
                    "under_safeguard": safe, "under_safeguard_verdict": score(want, safe),
                    "findings_changed_by_post_processing": sum(s != m for s, m in zip(as_run, as_model, strict=True)),
                    "findings_the_safeguard_restores_to_abstention": sum(s != x for s, x in zip(as_run, safe, strict=True))})
    summary = {col: {} for col in ("model_labels_verdict", "as_run_verdict", "under_safeguard_verdict")}
    for r in out:
        for col, counts in summary.items():
            counts[KIND[r[col]]] = counts.get(KIND[r[col]], 0) + 1
    Path("benchmarks/results/judge_recomputed.json").write_text(json.dumps({"databases": sys.argv[1:], "cases": out, "summary": summary}, indent=1))
    for r in out:
        print(f"{r['case']:28} expected {r['expected']:12} model: {r['model_labels_verdict']:22} as run: {r['as_run_verdict']:22} safeguard: {r['under_safeguard_verdict']}")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
