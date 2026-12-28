"""A spreadsheet for the legal reviewer, and the way back from it.

    uv run python scripts/review_sheet.py export                       # writes legal_data/reviews/review_sheet.csv, most important rows first
    uv run python scripts/review_sheet.py check  filled_sheet.csv      # validates a sheet the reviewer filled in; writes nothing
    uv run python scripts/review_sheet.py record filled_sheet.csv      # the REVIEWER runs this: adds the filled rows to reviews.json

Each row is one proposition a lawyer can decide on its own: a condition of a rule template with its burden, a rule as a
whole, or the expected answer of a benchmark case. The reviewer fills decision (approved, rejected, corrected,
clarification_requested or legally_indeterminate), comments, correction, and their own name, qualification, enrolment
number and the date. A row without a decision is skipped; a row with a decision but without the reviewer's identity is
refused. `record` is for the reviewer: the system and its authors do not run it on anyone's behalf, and no AI output is
a review. A review applies to one version of one item.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from ngj.symbolic import engine as E

SHEET = Path("legal_data/reviews/review_sheet.csv")
COLS = ["priority", "subject", "subject_version", "kind", "proposition", "burden_or_expected", "basis", "decision", "comments", "correction",
        "reviewer_name", "reviewer_qualification", "enrolment_or_bar_number", "review_date"]
IDENTITY = ["reviewer_name", "reviewer_qualification", "enrolment_or_bar_number", "review_date"]


def rows() -> list[dict]:
    lib = max((json.loads(f.read_text()) for f in E.RULES_DIR.glob("civil-rules-*.json")), key=lambda x: x["version"])
    out = []
    for r in lib["rules"]:
        cap = r.get("kind") == "capacity"
        prov = "; ".join(f"{p['act_key']} s.{p['number']}" for p in r["provisions"])
        out.append({"priority": 1 if cap else 2, "subject": r["id"], "subject_version": r["version"], "kind": "rule template (as a whole)",
                    "proposition": r["title"] + ". Not formalised: " + "; ".join(r.get("not_formalised", [])), "burden_or_expected": "", "basis": prov})
        for x in [*r.get("any_of", []), *r.get("answers", []), *r.get("elements", []), *r.get("defences", [])]:
            out.append({"priority": 1 if cap else 2, "subject": f"{r['id']}/{x['id']}", "subject_version": r["version"], "kind": "condition and its burden",
                        "proposition": x["text"] + (f" [answers {', '.join(x['answers'])}]" if x.get("answers") else ""), "burden_or_expected": x["burden"], "basis": prov})
    out.append({"priority": 1, "subject": "EVALUATION/disputed-document", "subject_version": lib["version"], "kind": "rule of evaluation",
                "proposition": "A condition supported only by a document the other side disputes is 'disputed': it is neither established nor refuted. "
                               "If a result turns on it, no view is taken. A disputed who-is-bound document (for example a guarantee) never gives the respondent the better position.",
                "burden_or_expected": "", "basis": "packages/ngj/symbolic/engine.py: check, evaluate"})
    out.append({"priority": 1, "subject": "EVALUATION/burden-not-discharged", "subject_version": lib["version"], "kind": "rule of evaluation",
                "proposition": "Where the claimant does not establish a condition it must show, no view is taken; the failure is not treated as evidence for the respondent. "
                               "The respondent is better supported only if a condition is shown false, an answer is established in whole, or the respondent is shown not to be the person bound.",
                "burden_or_expected": "", "basis": "packages/ngj/symbolic/engine.py: evaluate"})
    bench = json.loads(Path("benchmarks/legal_benchmark.json").read_text())
    for split, pr in (("frozen_test", 3), ("validation", 4), ("development", 5)):
        for c in bench["splits"][split]:
            d = json.loads(Path("benchmarks", c["set"], c["case"] + ".json").read_text())
            out.append({"priority": pr, "subject": c["case"], "subject_version": 1, "kind": f"benchmark case ({split})",
                        "proposition": d["case"]["title"] + ": " + d["case"]["summary"], "burden_or_expected": d["expected"]["direction"],
                        "basis": d["expected"]["why"] + f" [full record: benchmarks/{c['set']}/{c['case']}.json and docs/LEGAL_REVIEW_PACKAGE.md]"})
    return sorted(out, key=lambda r: r["priority"])


def read(path: str) -> list[dict]:
    """The filled rows of a sheet, validated. Raises on the first row that has a decision but is not a complete review."""
    done = []
    for n, r in enumerate(csv.DictReader(Path(path).read_text().splitlines()), 2):
        if not (r.get("decision") or "").strip():
            continue
        if r["decision"] not in E.DECISIONS:
            raise ValueError(f"line {n}: decision '{r['decision']}' is not one of {sorted(E.DECISIONS)}")
        if not all((r.get(k) or "").strip() for k in IDENTITY):
            raise ValueError(f"line {n} ({r['subject']}): a decision needs the reviewer's name, qualification, enrolment number and date")
        if r["decision"] == "corrected" and not (r.get("correction") or "").strip():
            raise ValueError(f"line {n} ({r['subject']}): 'corrected' needs the correction")
        done.append({"subject": r["subject"], "subject_version": int(r["subject_version"]), "decision": r["decision"], **{k: r[k].strip() for k in IDENTITY},
                     "comments": r.get("comments", ""), "correction": r.get("correction", "")})
    return done


def main() -> None:
    cmd = sys.argv[1]
    if cmd == "export":
        with SHEET.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows({**dict.fromkeys(COLS, ""), **r} for r in rows())
        print(len(rows()), "rows written to", SHEET)
        return
    done = read(sys.argv[2])
    print(len(done), "completed reviews in the sheet;", {d: sum(1 for r in done if r["decision"] == d) for d in sorted({r["decision"] for r in done})})
    if cmd == "record":
        existing = json.loads(E.REVIEWS.read_text())["reviews"] if E.REVIEWS.exists() else []
        key = lambda r: (r["subject"], r["subject_version"], r["reviewer_name"])
        kept = [r for r in existing if key(r) not in {key(x) for x in done}]
        E.REVIEWS.write_text(json.dumps({"reviews": [*kept, *done]}, indent=1, ensure_ascii=False))
        print("recorded in", E.REVIEWS)


if __name__ == "__main__":
    main()
