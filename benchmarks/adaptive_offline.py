"""Which stored symbolic runs would the adaptive controller have opened argument on? No model is called.

    uv run python benchmarks/adaptive_offline.py var/s4-dev-v3.db

Reads the stored symbolic runs made without advocacy (arm D) and with always-on advocacy (arm E) on the fourteen W cases,
applies symbolic.engine.triggers to each arm-D table, and sets that beside what always-on advocacy actually changed.
This shows how selective the controller is and whether it would have opened the cases where argument mattered; it does
not show what adaptive advocacy would have decided, which needs a model. Writes benchmarks/results/adaptive_offline.json.
"""
import json
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, "packages")
sys.path.insert(0, "benchmarks")
from judge_recompute import score

from ngj.symbolic import engine as E


def main() -> None:
    cases = {json.loads(f.read_text())["case"]["title"]: (f.stem, json.loads(f.read_text())["expected"]["direction"]) for f in Path("benchmarks/judge_cases_v3").glob("*.json")}
    plain, argued = {}, {}
    for title, state, opts in sqlite3.connect(sys.argv[1]).execute(
            "select c.title, p.state, p.options from proceedings p join cases c on c.id = p.case_id where p.status = 'completed' order by p.rowid"):
        f = ((json.loads(state).get("assessment") or {}).get("findings") or [{}])[0]
        s = f.get("symbolic")
        if title in cases and s and s["library_version"] == 3:
            (argued if json.loads(opts).get("advocacy") else plain).setdefault(title, (s, f["state"]))       # the first run of each
    os.environ["NGJ_RULE_LIBRARY"] = "3"
    rules = {r["id"]: r for r in E.load_rules()}
    rows = []
    for title, (s, state) in plain.items():
        name, want = cases[title]
        trig = E.triggers(rules[s["rule"]], s["conditions"], s["conflicts"], s["unsettled"])
        adv = argued[title][0]["advocacy"]
        rows.append({"case": name, "expected": want, "without_advocacy": score(want, [state]), "always_on_advocacy": score(want, [argued[title][1]]),
                     "always_on_changed_the_result": adv["state_before_argument"] != adv["state_after_argument"],
                     "controller_would_open": bool(trig), "triggers": [t["trigger"] for t in trig],
                     "conditions_opened": sorted({i for t in trig for i in t["conditions"]}), "conditions_in_table": len(s["conditions"])})
    rows.sort(key=lambda r: int(r["case"].split("-")[0][1:]))
    opened = [r for r in rows if r["controller_would_open"]]
    out = {"cases": rows, "n": len(rows), "controller_would_open": len(opened),
           "always_on_changed": [r["case"] for r in rows if r["always_on_changed_the_result"]],
           "of_those_the_controller_would_open": [r["case"] for r in opened if r["always_on_changed_the_result"]],
           "share_of_conditions_opened": round(sum(len(r["conditions_opened"]) for r in rows) / sum(r["conditions_in_table"] for r in rows), 2),
           "note": "Stored tables of arm D on the fourteen W cases, rule library v3. The W cases had been read when the controller was written."}
    Path("benchmarks/results/adaptive_offline.json").write_text(json.dumps(out, indent=1))
    for r in rows:
        print(r["case"], r["without_advocacy"], "|", r["always_on_advocacy"], "| changed", r["always_on_changed_the_result"], "| open", r["triggers"], r["conditions_opened"])
    print({k: v for k, v in out.items() if k != "cases"})


if __name__ == "__main__":
    main()
