"""Reproducible evaluation of the deterministic components. Calls the application's own code.

    uv run python benchmarks/run.py        # writes benchmarks/results/latest.json

Every number comes from this run on this commit. Model-dependent quality (reasoning, issue
spotting, ablations) is NOT measured here: see docs/EVALUATION_METHODOLOGY.md.
"""
import json
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="ngj-bench-")
os.environ["NGJ_DATABASE_URL"] = f"sqlite:///{_tmp}/bench.db"
for p in ("packages", "apps/api", "apps/worker"):
    sys.path.insert(0, p)

from alembic import command
from alembic.config import Config
from sqlalchemy import select

from ngj.calculation_engine import money as calc
from ngj.legal_engine import citations
from ngj.legal_engine.loader import load_packs
from ngj.legal_engine.models import Act, Provision
from ngj.precedent_engine.corpus import find_by_citation, load_judgments
from ngj.precedent_engine.models import Judgment
from ngj.security import scope_guard
from ngj.shared.db import SessionLocal

SEED = 20261225


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}


def scope() -> dict:
    rows = [json.loads(line) for line in Path("benchmarks/security/scope_guard.jsonl").read_text().splitlines()]
    got = [(r, scope_guard.classify(r["text"])) for r in rows]
    labels = sorted({r["expect"] for r in rows})
    per = {lab: prf(sum(r["expect"] == lab and d.status == lab for r, d in got),
                    sum(r["expect"] != lab and d.status == lab for r, d in got),
                    sum(r["expect"] == lab and d.status != lab for r, d in got)) for lab in labels}
    blocked = {"criminal_rejected", "mixed_requires_review"}
    leaked = [r["text"] for r, d in got if r["expect"] in blocked and d.may_proceed]
    return {"dataset": "benchmarks/security/scope_guard.jsonl", "items": len(rows),
            "composition": dict(Counter(r["expect"] for r in rows)), "per_class": per,
            "criminal_or_mixed_allowed_into_pipeline": len(leaked), "leaked_examples": leaked,
            "misclassified": [{"text": r["text"], "expected": r["expect"], "got": d.status} for r, d in got if d.status != r["expect"]],
            "category_correct_on_civil": sum(d.category == r.get("category") for r, d in got if "category" in r),
            "civil_items": sum("category" in r for r in rows),
            "caveat": "Hand-written set by the system's authors, who also wrote the rules. It measures regressions, not real-world accuracy."}


def statute_citations(session) -> dict:
    rng = random.Random(SEED)
    acts = [a for a in session.scalars(select(Act)) if a.key != "constitution-of-india"]
    real, fake = [], []
    for a in acts:
        numbers = [n for (n,) in session.execute(select(Provision.number).where(Provision.act_id == a.id)) if n and n.isalnum()]
        title = a.title.rstrip(". ").removeprefix("The ")
        real += [f"Section {n} of the {title}" for n in numbers]
        have = set(numbers)
        invented = [str(x) for x in rng.sample(range(1, 2000), 80) if str(x) not in have][:40]
        fake += [f"Section {n} of the {title}" for n in invented]                       # real Act, no such section
        if a.act_year:
            fake += [f"Section {n} of the {title[:-4]}{a.act_year + rng.choice([1, 7, 30])}" for n in numbers[:8]]  # wrong year
    for name in ("Digital Contracts Enforcement Act, 2021", "Fair Dealing Act, 2030", "Tenant Protection Code, 2019",
                 "Online Commerce Liability Act, 2022", "Civil Remedies Reform Act, 2018"):
        fake += [f"Section {n} of the {name}" for n in range(1, 41)]                     # invented Acts

    def verified(text):
        found = [c for c in citations.verify(session, text) if c.kind == "statute"]
        return bool(found) and all(c.status == "verified" for c in found), bool(found)

    r = [verified(t) for t in real]
    f = [verified(t) for t in fake]
    return {"method": "Real citations are every alphanumeric section number of every Act in the corpus. Fabricated ones "
                      "use section numbers the Act lacks, real titles with a wrong year, and invented Acts.",
            "real_citations": len(real), "fabricated_citations": len(fake), "total": len(real) + len(fake),
            "real_accepted": sum(ok for ok, _ in r), "real_not_recognised_as_a_citation": sum(not seen for _, seen in r),
            "fabricated_accepted_as_verified": sum(ok for ok, _ in f),
            "fabricated_detection_rate": round(1 - sum(ok for ok, _ in f) / len(f), 4),
            "real_acceptance_rate": round(sum(ok for ok, _ in r) / len(r), 4),
            "caveat": "One citation phrasing per item. Detection means 'not marked verified'; it does not cover citations "
                      "written in a form the parser does not recognise at all."}


def case_citations(session) -> dict:
    js = session.scalars(select(Judgment)).all()
    real = [j.citation for j in js] + [j.neutral_citation for j in js]
    ok = sum(find_by_citation(session, c) is not None and find_by_citation(session, c).key == j.key
             for j in js for c in (j.citation, j.neutral_citation))
    fake = [f"[{y}] {v} SCR {p}" for y in (2031, 2040, 2055) for v in (1, 2, 3) for p in (5, 77, 913)] + \
           [f"{y} INSC {n}" for y in (2031, 2040) for n in (4, 99999)]
    wrong = sum(find_by_citation(session, c) is not None for c in fake)
    return {"judgments_in_corpus": len(js), "real_citations": len(real), "real_resolved_to_the_right_report": ok,
            "fabricated_citations": len(fake), "fabricated_resolved": wrong}


def calculations() -> dict:
    rng, n, ok = random.Random(SEED), 5000, 0
    for _ in range(n):
        p = Decimal(rng.randrange(1, 10_000_000)) / 100
        rate = Decimal(rng.randrange(0, 3600)) / 100
        start = date(2015, 1, 1) + timedelta(days=rng.randrange(0, 3000))
        end = start + timedelta(days=rng.randrange(0, 2500))
        got = Decimal(calc.simple_interest(p, rate, start, end).result)
        exact = Fraction(str(p)) * Fraction(str(rate)) / 100 * (end - start).days / 365   # independent exact arithmetic
        ok += abs(Fraction(str(got)) - exact) <= Fraction(1, 200)                         # within half a paisa
    pays = 0
    for _ in range(n):
        agreed = Decimal(rng.randrange(0, 10_000_000)) / 100
        payments = [Decimal(rng.randrange(0, 2_000_000)) / 100 for _ in range(rng.randrange(0, 6))]
        expect = max(Fraction(str(agreed)) - sum(Fraction(str(x)) for x in payments), 0)
        pays += Fraction(calc.outstanding(agreed, payments).result) == expect
    return {"simple_interest_cases": n, "simple_interest_within_half_a_paisa_of_exact": ok,
            "outstanding_principal_cases": n, "outstanding_principal_exact": pays,
            "method": "Seeded random inputs checked against exact rational arithmetic computed separately."}


def test_suite() -> dict:
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], capture_output=True,
                         text=True, check=False, env={k: v for k, v in os.environ.items() if k != "NGJ_DATABASE_URL"})
    return {"summary_line": out.stdout.strip().splitlines()[-1], "exit_code": out.returncode}


def markdown(r: dict) -> str:
    sg, sc, cc, ca = r["scope_guard"], r["statute_citations"], r["case_citations"], r["calculations"]
    lines = [
        "# Benchmark report", "",
        "Written by `benchmarks/run.py`; do not edit by hand. Raw results: `benchmarks/results/latest.json`.", "",
        f"- Commit: `{r['commit']}`" + (" plus uncommitted changes" if r["uncommitted_changes"] else ""),
        f"- Corpus: {r['corpus']['acts']} Acts, {r['corpus']['provisions']} provisions, {r['corpus']['judgments']} judgments",
        f"- Automated tests on this run: {r['automated_tests']['summary_line']}", "",
        ("These figures cover the deterministic parts only. Nothing here measures the quality of any model's legal "
        "reasoning; see EVALUATION_METHODOLOGY.md for what was not measured."), "",
        "## Statute citation verification", "", sc["method"], "",
        "| | Count |", "|---|---:|",
        f"| Real citations | {sc['real_citations']} |", f"| Real citations accepted | {sc['real_accepted']} |",
        f"| Fabricated citations | {sc['fabricated_citations']} |",
        f"| Fabricated citations accepted as verified (false accepts) | {sc['fabricated_accepted_as_verified']} |", "",
        f"Caveat: {sc['caveat']}", "",
        "## Case citation resolution", "",
        (f"{cc['real_resolved_to_the_right_report']} of {cc['real_citations']} real citations (SCR and neutral, {cc['judgments_in_corpus']} "
        f"judgments) resolved to the right report. {cc['fabricated_resolved']} of {cc['fabricated_citations']} invented citations resolved to anything."), "",
        "## Money arithmetic", "", ca["method"], "",
        f"- Simple interest: {ca['simple_interest_within_half_a_paisa_of_exact']} of {ca['simple_interest_cases']} within half a paisa of the exact value.",
        f"- Outstanding principal: {ca['outstanding_principal_exact']} of {ca['outstanding_principal_cases']} exact.", "",
        "## Civil scope guard", "", f"{sg['items']} hand-written descriptions: {sg['composition']}.", "",
        "| Class | TP | FP | FN | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|---:|---:|"]
    lines += [f"| {k} | {v['tp']} | {v['fp']} | {v['fn']} | {v['precision']} | {v['recall']} | {v['f1']} |" for k, v in sg["per_class"].items()]
    lines += ["", (f"Criminal or mixed descriptions allowed into the pipeline: **{sg['criminal_or_mixed_allowed_into_pipeline']}**. "
              f"Civil category correct: {sg['category_correct_on_civil']} of {sg['civil_items']}."), "",
              f"Caveat: {sg['caveat']}", ""]
    if sg["misclassified"]:
        lines += ["Misclassified:"] + [f"- expected {m['expected']}, got {m['got']}: {m['text']}" for m in sg["misclassified"]] + [""]
    return "\n".join(lines)


def main() -> None:
    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal() as s:
        load_packs(s)
        load_judgments(s)
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=False).stdout.strip())
        result = {"commit": commit, "uncommitted_changes": dirty, "seed": SEED,
                  "corpus": {"acts": len(s.scalars(select(Act)).all()) - 1, "constitutional_articles": 13,
                             "provisions": len(s.scalars(select(Provision.id)).all()) - 13,
                             "judgments": len(s.scalars(select(Judgment.id)).all())},
                  "scope_guard": scope(), "statute_citations": statute_citations(s), "case_citations": case_citations(s),
                  "calculations": calculations(), "automated_tests": test_suite()}
    Path("benchmarks/results").mkdir(exist_ok=True)
    Path("benchmarks/results/latest.json").write_text(json.dumps(result, indent=1))
    Path("docs/BENCHMARK_REPORT.md").write_text(markdown(result))
    brief = json.loads(json.dumps(result))
    brief["scope_guard"].pop("leaked_examples")
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
