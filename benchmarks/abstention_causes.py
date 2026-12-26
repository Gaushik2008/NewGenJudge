"""Why did a run take no view on a case that has a supported answer? Read from stored runs; no model is called.

    uv run python benchmarks/abstention_causes.py ../NewGenJudge-bench/var/matrix-super.db [more.db ...]

For every finding without a side, in cases whose expected direction is A, B or both, the cause is read from what the
run recorded: the safeguards that fired, the element table, the fact records and the retrieval. One cause per
finding, the first that applies in the order below. Writes benchmarks/results/abstention_causes.json.
"""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

SIDES = ("a_better_supported", "b_better_supported", "both_partially_supported")


def cause(f: dict, law: dict) -> str:
    guards, facts, els = " | ".join(f.get("guards", [])), f.get("facts", []), f.get("elements", [])
    if "conflicting assessments" in guards:
        return "contradictory model outputs: the label and the model's own element table named different results"
    if "would show" in guards and "took no view" in guards:
        return "model abstained although its own table showed a side (conservative label)"
    if any(x["verification"].startswith("unresolved") for x in facts):
        return "fact attribution: the two readings of whom a fact favours disagreed"
    if any("not in the cited document" in x["verification"] for x in facts):
        return "verification: the passage given for a fact is not the document's exact words"
    if any(x["verification"].startswith("unverified: no independent") for x in facts):
        return "verification: no independent attribution reading was obtained"
    if any(x["verification"].startswith("disputed") for x in facts):
        return "genuine uncertainty: the fact rests on a disputed document"
    if "withdrawn to match the element table" in guards:
        return "element mapping: the model's label took a side but its table left a required element unshown"
    if els and any(e["status"] != "established" and not e.get("facts") for e in els):
        return "element mapping: a required element was listed with no fact offered for it"
    if not law.get("statutes") and not law.get("judgments"):
        return "missing legal retrieval"
    if not f.get("evidence_ids"):
        return "missing evidence: the finding cites no document"
    return "model found the burden not discharged, with nothing recorded against its table"


def main() -> None:
    expected = {json.loads(f.read_text())["case"]["title"]: (f.stem, json.loads(f.read_text())["expected"]["direction"])
                for d in ("benchmarks/judge_cases", "benchmarks/judge_cases_v2") for f in Path(d).glob("*.json")}
    out = {}
    for path in sys.argv[1:]:
        counts, rows, seen = Counter(), [], {}
        for title, state in sqlite3.connect(path).execute(
                "select c.title, p.state from proceedings p join cases c on c.id = p.case_id where p.status = 'completed' order by p.rowid"):
            seen[title] = json.loads(state)      # the last run of each case
        for title, st in seen.items():
            name, want = expected.get(title, (title, "?"))
            findings = st["assessment"]["findings"]
            if want not in ("A", "B", "both"):
                continue
            for f in findings:
                if f["state"] not in SIDES:
                    c = cause(f, st.get("judge_research") or {})
                    counts[c] += 1
                    rows.append({"case": name, "issue": f["issue_id"], "state": f["state"], "model_state": f.get("model_state"), "cause": c})
        out[Path(path).name] = {"findings_without_a_side_in_decidable_cases": sum(counts.values()), "causes": dict(counts.most_common()), "findings": rows}
        print(Path(path).name, sum(counts.values()))
        for c, n in counts.most_common():
            print(f"  {n:3}  {c}")
    Path("benchmarks/results/abstention_causes.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
