"""Write docs/LEGAL_REVIEW_PACKAGE.md: everything a qualified Indian lawyer needs to review the rule templates and the
expected answers of the evaluation cases.   uv run python scripts/gen_legal_review.py

Nothing here records a review. Reviews are entered by the reviewer in legal_data/reviews/reviews.json (see the template
beside it); this script only shows which items have one.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.models import Act, Provision
from ngj.shared.db import SessionLocal
from ngj.symbolic import engine as E


def main() -> None:
    lib = max((json.loads(f.read_text()) for f in E.RULES_DIR.glob("*.json")), key=lambda x: x["version"])
    reviews = {(r["subject"], r["subject_version"]): r for r in E.recorded_reviews()}
    s = SessionLocal()
    text = {(k, n): (t, x) for k, n, t, x in s.execute(select(Act.key, Provision.number, Provision.title, Provision.text).join(Provision.act))}

    def status(subject, version) -> str:
        r = reviews.get((subject, version))
        return f"**{r['decision']}** by {r['reviewer_name']} ({r['reviewer_qualification']}, {r['enrolment_or_bar_number']}) on {r['review_date']}" if r else "**not reviewed**"
    out = ["# Legal review package", "",
           ("Written by `scripts/gen_legal_review.py`; do not edit by hand. **For a qualified Indian lawyer.** Nothing in this document has been "
           "reviewed unless a line says so with a reviewer's name."), "",
           "## What is asked of the reviewer", "",
           ("1. For each rule template: are the conditions the right ones for that kind of claim, is each burden on the right party, is anything "
           "material missing (an element, a defence, an exception, a procedural bar), and is the list of what is \"not formalised\" complete?"),
           ("2. For each evaluation case: is the expected answer the one the documents support? The answers were written by the system's authors "
           "or by a language model acting as a case writer."),
           ("3. Record each decision in `legal_data/reviews/reviews.json` (template beside it): approved, rejected, corrected, clarification_requested "
           "or legally_indeterminate, with your name, qualification, enrolment number and the date. A review applies to one version of one item; "
           "when a rule changes its version it needs review again."), "",
           ("\"Expected direction\" means: A = the claimant's position is better supported on the admitted documents; B = the respondent's; "
           "both = each is supported in part; insufficient = the admitted documents do not decide it. The system gives non-binding assessments only."), "",
           f"## Part 1: rule templates (library version {lib['version']})", "", lib["status"], ""]
    for r in lib["rules"]:
        out += [f"### {r['id']} version {r['version']}: {r['title']}", "", f"Review status: {status(r['id'], r['version'])}", "",
                f"Jurisdiction: {r['jurisdiction']}. Effective from {r['effective_from']}. Depends on: {', '.join(r['dependencies']) or 'nothing'}.", "",
                "| Id | Condition | Burden |", "|---|---|---|"]
        out += [f"| {x['id']} | {x['text']} | {x['burden']} |" for x in [*r.get("any_of", []), *r.get("answers", []), *r.get("elements", []), *r.get("defences", [])]]
        if r.get("any_of"):
            out += ["", "At least one of these must be shown by the claimant. Notes: " + " ".join(f"({n + 1}) {t}." for n, t in enumerate(r["notes"]))]
        if r.get("remedy"):
            out += ["", f"Remedy eligibility: {r['remedy']['eligibility']}. Remedy calculation: {r['remedy']['calculation']}.",
                    "Procedural: " + " ".join(r["procedural"])]
        out += ["", "Not formalised (always reported as unresolved): " + "; ".join(r["not_formalised"]) + ".", "", "Provisions relied on (text as held in the corpus):", ""]
        for p in r["provisions"]:
            title, body = text.get((p["act_key"], p["number"]), ("NOT IN CORPUS", ""))
            out += [f"- **{p['act_key']} s. {p['number']}: {title}** {' '.join(body.split())[:900]}{'…' if len(body) > 900 else ''}"]
        out += ["", "Reviewer: decision ____ ; corrections ____", ""]
    out += ["## Part 2: evaluation cases and their expected answers", ""]
    for f in sorted(Path("benchmarks").glob("judge_cases*/*.json"), key=lambda p: (p.parent.name, p.stem)):
        d = json.loads(f.read_text())
        rule, provisional = E.compile_issue(f"{d['case']['title']} {d['case']['summary']} " + " ".join(x["statement"] for x in d["submissions"].values()), d["case"]["state"])
        out += [f"### {f.parent.name}/{f.stem}: {d['case']['title']}", "", f"Review status: {status(f.stem, 1)}", "",
                f"{d['case']['state']}, dispute date {d['case']['dispute_date']}, amount claimed Rs {d['case']['amount_claimed']}. {d['case']['summary']}", "",
                f"- Party A (claimant) says: {d['submissions']['A']['statement']}", f"- Party B (respondent) says: {d['submissions']['B']['statement']}"]
        out += [f"- Document from Party {e['side']}, \"{e['title']}\" ({e['stance']} by the other side): {e['text']}" for e in d["evidence"]]
        out += ["", f"**Expected direction: {d['expected']['direction']}.** {d['expected']['why']}",
                f"Rule template the system would apply: {rule['id']} v{rule['version']}" + (" (general template: nothing specific matched)" if provisional else "") + ".",
                "", "Reviewer: decision ____ ; if corrected, the right answer and why ____", ""]
    Path("docs/LEGAL_REVIEW_PACKAGE.md").write_text("\n".join(out))
    print(len(lib["rules"]), "rules,", len(list(Path("benchmarks").glob("judge_cases*/*.json"))), "cases")


if __name__ == "__main__":
    main()
