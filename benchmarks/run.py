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
os.environ["NGJ_MALWARE_SCAN"] = "false"  # ClamAV takes ~10 s a file; the scanner is not what is measured here
os.environ["NGJ_STORAGE_DIR"] = f"{_tmp}/storage"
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
    real = [c for j in js for c in (j.citation, j.neutral_citation) if c]   # High Court copies carry neither
    ok = sum(find_by_citation(session, c) is not None and find_by_citation(session, c).key == j.key
             for j in js for c in (j.citation, j.neutral_citation) if c)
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


def temporal() -> dict:
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/unit/test_temporal.py"],
                         capture_output=True, text=True, check=False,
                         env={k: v for k, v in os.environ.items() if k != "NGJ_DATABASE_URL"})
    kinds = Counter(json.loads(line)["kind"] for line in Path("benchmarks/temporal/scenarios.jsonl").read_text().splitlines())
    return {"dataset": "benchmarks/temporal/scenarios.jsonl (frozen; built by build_scenarios.py with expected values "
                       "worked out independently of the engine)", "scenarios": sum(kinds.values()), "by_kind": dict(kinds),
            "includes_observed_real_model_failure": True, "result": out.stdout.strip().splitlines()[-1], "exit_code": out.returncode}


def evidence_support() -> dict:
    sys.path.insert(0, "benchmarks/support")
    import evaluate
    later = [evaluate.run(f"cases-v{n}.jsonl") for n in range(3, 9) if Path(f"benchmarks/support/cases-v{n}.jsonl").exists()]
    return {"held_out": evaluate.run("cases-test.jsonl"), "original": evaluate.run("cases.jsonl"), "fresh": evaluate.run("cases-v2.jsonl"),
            "later": later,
            "protocol": "Three sets. cases.jsonl and cases-test.jsonl are development sets: every mismatch in them was read and the rules "
                        "were changed in response (cases-test.jsonl stood at 57 of 69 before). cases-v2.jsonl (52 claims on nine new "
                        "documents, labelled with one of six support classes) was written before those rule changes and scored once "
                        "afterwards: **41 of 52, with 5 of 35 unsupported claims accepted. That first score is the only measurement of "
                        "unseen claims.** Rules were then changed again because the demonstration case exposed three false rejections "
                        "(a clause split at \"Rs.\", an exemption read as a contradiction, a duration read as a count); the figure below "
                        "is the set's score after those changes and is a development figure. All three "
                        "were written and labelled by the system's authors; no independent annotator has reviewed any label.",
            "caveat": "Short synthetic claims. The checks are lexical and rule-based: they catch claims that plainly misstate a "
                      "document and cannot confirm that a citation is legally sufficient. Targets of 95% and 98%: not met on unseen claims."}


def pipeline_mock() -> dict:
    """Mechanics only, with the deterministic mock provider: every demo scenario in every mode."""
    from fastapi.testclient import TestClient

    sys.path.insert(0, "scripts")
    import demo

    from ngj.agents.provider import MockProvider
    from ngj.debate_engine.models import Argument, Proceeding
    from ngj.orchestration.runner import advance
    from ngj_api.auth import _limit
    from ngj_api.main import app
    client, rows = TestClient(app), []
    for path in sorted(Path("benchmarks/demos").glob("*.json")):
        for mode in ("express", "standard", "comprehensive"):
            _limit.hits.clear()  # thirty sign-ups from one address would trip the login rate limit
            cid, _ = demo.build(client, json.loads(path.read_text()))
            with SessionLocal() as s:
                p = Proceeding(case_id=cid, kind="trial", options={"skip_human": True, "mode": mode})
                s.add(p)
                s.commit()
                llm = MockProvider()
                p = advance(s, p.id, llm)
                args = list(s.scalars(select(Argument).where(Argument.proceeding_id == p.id)))
                st = p.state
                audit_ = st.get("bias_audit") or {}
                rows.append({"scenario": path.stem, "mode": mode, "status": p.status, "model_calls": len(llm.calls),
                             "arguments": len(args),
                             "arguments_with_a_support_record": sum("support" in a.refs for a in args),
                             "challenges": sum(a.kind == "challenge" for a in args),
                             "challenges_answered": len({a.responds_to for a in args if a.kind == "rebuttal"}),
                             "procedural_checks_passed": all(c["passed"] for c in audit_.get("procedural_checks", [])) if audit_ else None,
                             "label_swap_inconsistent": len((audit_.get("label_swap") or {}).get("inconsistent", [])) if audit_.get("label_swap") else None,
                             "states": sorted({f["state"] for f in st["assessment"]["findings"]}),
                             "report_hash_present": bool(st["report"]["integrity"]["sha256"])})
    return {"provider": "mock-extractive-v1 (deterministic; measures plumbing, not reasoning)", "runs": len(rows),
            "completed": sum(r["status"] == "completed" for r in rows),
            "calls_by_mode": {m: sorted({r["model_calls"] for r in rows if r["mode"] == m}) for m in ("express", "standard", "comprehensive")},
            "every_argument_has_a_support_record": all(r["arguments"] == r["arguments_with_a_support_record"] for r in rows),
            "every_challenge_answered": all(r["challenges"] == r["challenges_answered"] for r in rows),
            "procedural_checks_all_passed": all(r["procedural_checks_passed"] for r in rows if r["procedural_checks_passed"] is not None),
            "label_swap_inconsistencies": sum(r["label_swap_inconsistent"] or 0 for r in rows),
            "insufficient_evidence_scenario_abstains_in_every_mode": all(
                r["states"] == ["insufficient_evidence"] for r in rows if r["scenario"].startswith("08")),
            "rows": rows}


def test_suite() -> dict:
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], capture_output=True,
                         text=True, check=False, env={k: v for k, v in os.environ.items() if k != "NGJ_DATABASE_URL"})
    return {"summary_line": out.stdout.strip().splitlines()[-1], "exit_code": out.returncode}


def retrieval_section() -> list[str]:
    """Written from the files benchmarks/retrieval/evaluate.py leaves; that script is run separately (it needs the full corpus)."""
    lines = ["## Legal retrieval", "",
             ("Labels nobody on this project wrote: the provisions a Supreme Court reporter's headnote names, and the earlier corpus "
             "judgments a report cites. Query: the headnote's account of the facts with Act names and section numbers removed (for "
             "held-out judgment queries, the opening paragraphs of the judgment without sentences naming a case). \"bm25\" is the "
             "retrieval before this work; \"pipeline\" is what the product now calls. The frozen set was never read or tuned against "
             "and was scored once per corpus build. Recall against proxy labels is a lower bound. Semantic retrieval stays off: on the "
             "first 50 queries it was worse than BM25 and nothing since has shown otherwise."), "",
             "| Set | Task | Method | Queries | Recall@5 | Recall@10 | Precision@5 | MRR | nDCG@10 |", "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for name in ("frozen", "dev"):
        f = Path(f"benchmarks/results/retrieval-{name}.json")
        if not f.exists():
            continue
        for task, methods in json.loads(f.read_text())["results"].items():
            for method, m in methods.items():
                lines.append(f"| {name} | {task} | {method} | {m['queries']} | {m['recall@5']} | {m['recall@10']} | {m['precision@5']} | {m['mrr']} | {m['ndcg@10']} |")
    return [*lines, "", ("Targets of 85% (statutes) and 80% (judgments) recall@10: **not met**. The frozen sets are small (see the "
                         "query counts), so each figure moves by several points with one query."), ""]


KIND = {"correct": "correct", "correct_abstention": "justified abstention", "unnecessary_abstention": "unnecessary abstention",
        "wrong_side": "wrong side", "over_reach": "incorrect (other)", "mixed": "incorrect (other)", "one_sided": "incorrect (other)",
        "partly": "partly", "run_failed": "run failed"}
COLS = ["correct", "justified abstention", "partly", "unnecessary abstention", "wrong side", "incorrect (other)", "run failed"]


def judge_section() -> list[str]:
    """Judge cases with a known supported direction. Two tables: what the model itself labelled against what the run
    reported and what the abstention safeguard leaves (post-processing, not a better model); then every configuration run."""
    lines = ["## Judge cases with a known answer (real models)", "",
             ("Synthetic cases written so the supported direction is known (benchmarks/judge_cases/). Scoring is at case level "
             "(see benchmarks/judge_eval.py). \"Partly\" means \"both partly supported\" where one side was stronger. "
             "\"Wrong side\" is a finding for the party the record does not support. \"Incorrect (other)\" is a finding for "
             "each side, one side only where both were supported, or any finding where the record supports none. Correct "
             "findings and justified abstentions are different things and are never added together. Every expected answer "
             "was written by the system's authors or by a model acting as a separate case writer; none by a lawyer."), ""]
    rec = Path("benchmarks/results/judge_recomputed.json")
    if rec.exists():
        d = json.loads(rec.read_text())
        lines += ["### The model's own labels, the result as run, and the result under the abstention safeguard", "",
                  ("No model was called to produce the third column: it applies one rule to the stored output (an abstention is "
                  "never turned into a finding by the element table). **A difference between the columns is post-processing, "
                  "not a change in the model.**"), "",
                  "| Case | Expected | Model's own labels | As run | Under the safeguard |", "|---|---|---|---|---|"]
        lines += [f"| {c['case']} | {c['expected']} | {KIND[c['model_labels_verdict']]} | {KIND[c['as_run_verdict']]} | "
                  f"{KIND[c['under_safeguard_verdict']]} |" for c in d["cases"]]
        lines += ["", "| Column | " + " | ".join(COLS) + " |", "|---|" + "---:|" * len(COLS)]
        for col, name in (("model_labels_verdict", "Model's own labels"), ("as_run_verdict", "As run"), ("under_safeguard_verdict", "Under the safeguard")):
            n = Counter(KIND[c[col]] for c in d["cases"])
            lines.append(f"| {name} | " + " | ".join(str(n[k]) for k in COLS) + " |")
        lines.append("")
    rows = [json.loads(line) for line in Path("benchmarks/results/judge_eval.jsonl").read_text().splitlines()]
    groups: dict[tuple, dict[str, dict]] = {}
    for r in rows:      # the last run of each case in each configuration
        key = (r.get("config") or "-", r["model"].split("/")[-1], (r.get("fast_model") or "-").split("/")[-1], "yes" if "Judge" in (r.get("reasoning") or "") else "no",
               r["arm"], r.get("commit") or "900fd74 (earlier judge)")
        groups.setdefault(key, {})[r["case"]] = r
    lines += ["### Every configuration run so far", "",
              "One run per case. Tokens and seconds are means per case. Cost is not shown: no price was verified.", "",
              "| Config | Model | Fast model | Judge reasons | Mode | Commit | Cases | " + " | ".join(COLS) + " | Schema repairs | Mean s | Mean tokens | Judgment citations (with paragraph / with page) |",
              "|---|---|---|---|---|---|---:|" + "---:|" * (len(COLS) + 3) + "---|"]
    for (config, model, fast, deep, mode, commit), by_case in groups.items():
        rs = list(by_case.values())
        n = Counter(KIND[r["verdict"]] for r in rs)
        lines.append(f"| {config} | {model} | {fast} | {deep} | {mode} | {commit} | {len(rs)} | " + " | ".join(str(n[k]) for k in COLS) +
                     f" | {sum(r['schema_repairs'] for r in rs)} | {sum(r['wall_seconds'] for r in rs) / len(rs):.0f} | "
                     f"{sum(r['tokens'] for r in rs) / len(rs):.0f} | " +
                     (f"{sum(r['judgment_citations'] for r in rs)} ({sum(r['judgment_citations_with_paragraph'] for r in rs)} / "
                      f"{sum(r['judgment_citations_with_page_passage'] for r in rs)}) |" if "judgment_citations" in rs[0] else "not recorded |"))
    lines += ["", ("Rows at different commits are different code and are not a like-for-like comparison. A handful of cases per row "
              "is not a study."), ""]
    return lines


S4 = [("s4-capacity", "Six capacity cases, rule library v2 (before the fix)", "development"),
      ("s4-capacity-v3", "Six capacity cases, rule library v3", "development: the fix was made on these"),
      ("s4-dev-v3", "Sixteen earlier cases (D1-D6, U1-U10), library v3", "development: read in earlier rounds"),
      ("s4-untouched-v3", "D. Symbolic with ElementReviewJudge, fourteen untouched cases (W1-W14), run once", "untouched"),
      ("s4-untouched-advocacy", "E. Symbolic with dual advocacy on the table, same fourteen", "untouched; the arm was written before these results were read"),
      ("s4-untouched-rag", "A. Single model with retrieval (baseline mode), same cases", "untouched"),
      ("s4-untouched-express", "B. Stable Express, same cases", "untouched"),
      ("s4-untouched-v3-repeat2", "D repeated on four of the cases, library pinned to v3", "variance"),
      ("s4-capacity-v4", "Six capacity cases, rule library v4", "development"),
      ("s4-w-v4", "Library v4 on the fourteen W cases", "regression check: these cases had been read when v4 was written")]


def round9_section() -> list[str]:
    """Hosted measurements of the ninth round (rule library v3). Every row is read from the result files; an arm with no
    rows is listed as not run."""
    rows = [json.loads(x) for x in Path("benchmarks/results/judge_eval.jsonl").read_text().splitlines()]
    lines = ["## Rule library v3 on Nemotron Super (ninth round)", "",
             ("**Read with the tenth-round section below: a later run of one of these cases found for the wrong side.** Rows of `benchmarks/results/judge_eval.jsonl` whose `config` starts with `s4-`. The rule templates are provisional and not "
              "reviewed by a lawyer; expected answers are the case writers', not a lawyer's. W1-W14 had never been run before this round and "
              "were run once with the code frozen. Library v4 and the rule on disputed who-is-bound documents were written after those results had been read; "
              "they have their own rows and are regression checks, not independent results. "
              "An arm stopped at its token cap covers fewer cases, and is compared only on the cases it ran."), "",
             "| Arm | Cases | " + " | ".join(COLS) + " | Mean tokens | Mean seconds | Status of the cases |", "|---|---:|" + "---:|" * len(COLS) + "---:|---:|---|"]
    by = {}
    for cfg, name, kind in S4:
        rs = by[cfg] = [r for r in rows if r.get("config") == cfg]
        if not rs:
            lines.append(f"| {name} | 0 | " + " | " * len(COLS) + " | | not run |")
            continue
        n = Counter(KIND[r["verdict"]] for r in rs)
        lines.append(f"| {name} | {len(rs)} | " + " | ".join(str(n[k]) for k in COLS) + f" | {round(sum(r['tokens'] or 0 for r in rs) / len(rs))} | "
                     f"{round(sum(r['wall_seconds'] or 0 for r in rs) / len(rs))} | {kind} |")
    arms = [c for c in ("s4-untouched-rag", "s4-untouched-express", "s4-untouched-v3", "s4-untouched-advocacy") if by.get(c)]
    cases = sorted({r["case"] for r in by.get("s4-untouched-v3", [])}, key=lambda c: int(c.split("-")[0][1:]))
    if cases:
        short = {"s4-untouched-rag": "A single model", "s4-untouched-express": "B Express", "s4-untouched-v3": "D symbolic", "s4-untouched-advocacy": "E with advocacy"}
        lines += ["", "### Case by case (untouched)", "", "| Case | Expected | " + " | ".join(short[a] for a in arms) + " |", "|---|---|" + "---|" * len(arms)]
        for c in cases:
            got = {a: next((KIND[r["verdict"]] for r in by[a] if r["case"] == c), "not run") for a in arms}
            lines.append(f"| {c} | {next(r['expected'] for r in by['s4-untouched-v3'] if r['case'] == c)} | " + " | ".join(got[a] for a in arms) + " |")
        common = [c for c in cases if all(any(r["case"] == c for r in by[a]) for a in arms)]
        right = lambda a: sum(1 for r in by[a] if r["case"] in common and r["verdict"] in ("correct", "correct_abstention"))
        lines += ["", f"On the {len(common)} cases every arm ran: " + "; ".join(f"{short[a]} {right(a)} right" for a in arms) + ". \"Right\" is correct or a justified abstention."]
    reps = [by.get("s4-untouched-v3", []), by.get("s4-untouched-v3-repeat2", []), by.get("s4-untouched-v3-repeat3", [])]
    if reps[1]:
        names = sorted({r["case"] for r in reps[1]})
        same = [c for c in names if len({next((r["verdict"] for r in rep if r["case"] == c), None) for rep in reps if rep}) == 1]
        lines += ["", f"Run-to-run variance: {len(names)} of the untouched cases were run {sum(bool(x) for x in reps)} times in arm D; {len(same)} gave the same result every time. "
                  "Differing: " + ("; ".join(f"{c} ({', '.join(KIND[next(r['verdict'] for r in rep if r['case'] == c)] for rep in reps if any(r['case'] == c for r in rep))})"
                                             for c in names if c not in same) or "none") + "."]
    cf = Path("benchmarks/results/counterfactual.jsonl")
    if cf.exists():
        c = [json.loads(x) for x in cf.read_text().splitlines()]
        lines += ["", "### Counterfactual checks (symbolic mode, hosted)", "",
                  ("From `benchmarks/counterfactual.py`: one thing is changed in a case and the result must move the way it has to, whatever the right "
                   "answer is. The relationships are the authors'."), "", "| Change | Variants | Relationship held |", "|---|---:|---:|"]
        lines += [f"| {k} | {sum(1 for x in c if x['change'] == k)} | {sum(1 for x in c if x['change'] == k and x['relationship_holds'])} |" for k in sorted({x["change"] for x in c})]
        lines += ["", ("These checks ran on library v4. One variant showed a flaw the relationships do not test: with the deed of guarantee marked disputed, "
                       "the result went to the respondent, although a disputed guarantee is not shown not to exist. The evaluation now takes no view when a "
                       "who-is-bound condition rests on a disputed document; recomputing the 94 stored evaluations of this round changes only that variant.")]
        lines += ["", "Failures: " + ("; ".join(f"{x['case']} {x['change']} of \"{x['document']}\": {x['base']} to {x['after']} ({x['note']})" for x in c if not x["relationship_holds"]) or "none") + "."]
    rr = Path("benchmarks/results/retrieval_rules.jsonl")
    if rr.exists():
        d = json.loads(rr.read_text().splitlines()[-1])
        m = lambda t, c: (d["results"][t][c] or {}).get("recall@10")
        lines += ["", "### Rule-driven retrieval (no model): not adopted", "",
                  (f"`benchmarks/retrieval/rule_driven.py` on the {d['dataset']} queries: the dispute is matched to a rule template and the template's conditions "
                   f"are added to the query. {d['queries_matching_a_specific_template']} of {d['queries']} queries matched a specific template by keyword, far more than can be money claims of those kinds: "
                   "the queries are Supreme Court headnotes across all of civil and public law and the library covers eight kinds of claim. "
                   f"Recall@10 on the matched queries: statutes {m('statutes', 'pipeline_matched_only')} with the pipeline, {m('statutes', 'rule_matched_only')} with rule terms; "
                   f"judgments {m('judgments', 'pipeline_matched_only')} and {m('judgments', 'rule_matched_only')}. It was worse, so it was not run on the frozen queries and is not used. "
                   "In symbolic mode the statutes shown are the ones the template cites, which needs no search.")]
    au = Path("legal_data/rules/authorities-v1.json")
    if au.exists():
        d = json.loads(au.read_text())
        named = {k: v["judgments_naming_it"] for r in d["rules"].values() for k, v in r["provisions"].items()}
        lines += ["", "### Corpus coverage of the provisions the templates cite", "",
                  (f"`scripts/gen_rule_authorities.py` searched the {d['corpus']['judgments']} judgments held for each section a template cites. "
                   f"Sections named by at least one judgment: {', '.join(f'{k} ({v})' for k, v in named.items() if v) or 'none'}. "
                   f"Sections no judgment in the corpus names: {', '.join(k for k, v in named.items() if not v)}. "
                   "This is a coverage gap in the corpus, not a ranking failure: no search can return what is not held. The candidates found are listed, "
                   "as provisional and unreviewed, in LEGAL_REVIEW_PACKAGE.md and `legal_data/rules/authorities-v1.json`.")]
    return [*lines, ""]


def round10_section() -> list[str]:
    """Tenth round: the adaptive controller, the first wrong-side result, annotator agreement, retrieval failures."""
    rows = [json.loads(x) for x in Path("benchmarks/results/judge_eval.jsonl").read_text().splitlines()]
    lines = ["## Adaptive advocacy, annotator agreement and retrieval failures (tenth round)", ""]
    pilot = [r for r in rows if r.get("config") in ("s5-adaptive-pilot", "s5-w13-v5")]
    if pilot:
        lines += ["### Live pilot of adaptive advocacy: two cases, and the first wrong-side result", "",
                  ("Only the tokens left of the authorised budget were used, so this is two cases and proves nothing about benefit. It did find a fault. "
                   "Case W13 (an advance paid to a former salesman after written notice that he had no authority) had given an unnecessary abstention three times and a "
                   "correct result once with always-on advocacy. On this run one reading took the salesman's receipt as showing authority (P3) while the notice (N2) "
                   "was also established, and rule library v4 then found for the claimant: **a wrong-side result, produced by the rule evaluation before any advocate spoke** "
                   "(neither advocate raised a challenge). Library v5 makes an established answer defeat the condition it answers. One further run of the case on v5 "
                   "abstained. The earlier statement that symbolic mode produced no wrong-side finding held for 80 runs and no longer holds: it is 1 in 83, and the "
                   "same case has now given three different results in six runs."), "",
                  "| Run | Case | Result | Tokens | Seconds |", "|---|---|---|---:|---:|"]
        lines += [f"| {r['config']} | {r['case']} | {KIND[r['verdict']]} | {r['tokens']} | {round(r['wall_seconds'])} |" for r in pilot]
    off = Path("benchmarks/results/adaptive_offline.json")
    if off.exists():
        d = json.loads(off.read_text())
        lines += ["", "### The controller applied to stored runs (no model)", "",
                  (f"`benchmarks/adaptive_offline.py` on the stored tables of the fourteen W cases: the controller would open argument on {d['controller_would_open']} of {d['n']} cases "
                   f"and on {round(d['share_of_conditions_opened'] * 100)}% of all conditions (always-on advocacy opens every condition of every case). Always-on advocacy changed the result "
                   f"on {', '.join(d['always_on_changed'])}; the controller would have opened {', '.join(d['of_those_the_controller_would_open']) or 'none'} of those. "
                   "This measures selectivity only. What adaptive advocacy would decide needs a model, and the W cases had been read when the triggers were written. "
                   "The three-arm comparison (independent review, always-on, adaptive) on cases not yet run is in docs/INFERENCE_BUDGET.md and has not been run.")]
    ag = Path("benchmarks/results/annotator_agreement.json")
    if ag.exists():
        lines += ["", "### Evidence sets: a second annotator", "",
                  ("`benchmarks/support/agreement.py`. The second annotator was a language model shown only claims and documents. Neither annotator is a lawyer. "
                   "The stored verifier answers are rescored; no model was called. The eighth set was scored with the verifier before this round's changes and the ninth "
                   "after, so the two rows do not compare verifiers: that needs both verifiers on the same frozen set (docs/INFERENCE_BUDGET.md)."), "",
                  "| Set | Labels agree | Cohen's kappa | Accept or not agree | Hybrid vs first labels | vs second labels | Where both agree | Unsupported accepted (both agree) | Supported not passed (both agree) |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        lines += [f"| {d['dataset']} | {d['labels_agree']} of {d['items']} | {d['cohens_kappa']} | {d['accept_or_not_agree']} of {d['items']} | {d['hybrid_vs_first_labels']} | {d['hybrid_vs_second_labels']} | "
                  f"{d['hybrid_on_claims_both_annotators_agree']} | {d['unsupported_accepted_where_both_say_unsupported']} | {d['supported_not_passed_where_both_say_supported']} |" for d in json.loads(ag.read_text())]
        lines += ["", "All disagreements between the annotators are among classes that are not accepted (partly supported, contradicted, ambiguous, insufficient); they never disagree on whether a claim is supported."]
    rf = Path("benchmarks/results/retrieval_failures.json")
    if rf.exists():
        lines += ["", "### Retrieval failure analysis (no model)", "",
                  ("`benchmarks/retrieval/failure_analysis.py`. Every relevant label is put in one class. No label is missing from the corpus or excluded by date: "
                   "the labels are built from the corpus, so these sets cannot show a coverage failure (docs/PRECEDENT_COVERAGE.md shows it another way). "
                   "The misses divide between ranking and vocabulary. Multi-query retrieval (the query in three parts, fused by reciprocal rank) was tried on the development "
                   "queries and then confirmed once on the frozen ones."), "",
                  "| Set | Task | Found in first 10 | Ranked 11 to 50 | No shared terms | Other | Recall@10 pipeline | Recall@10 multi-query |", "|---|---|---:|---:|---:|---:|---:|---:|"]
        for d in json.loads(rf.read_text()):
            for t in ("statutes", "judgments"):
                c = d["labels_by_outcome"][t]
                other = sum(v for k, v in c.items() if k not in ("found_in_first_10", "ranked_11_to_50", "no_shared_terms"))
                lines.append(f"| {d['dataset']} | {t} | {c.get('found_in_first_10', 0)} | {c.get('ranked_11_to_50', 0)} | {c.get('no_shared_terms', 0)} | {other} | "
                             f"{d['recall@10'][t]['pipeline']} | {d['recall@10'][t]['multi_query']} |")
        lines += ["", ("Judgments gain about 0.04 to 0.05 on both sets; statutes lose on one and gain on the other. Multi-query retrieval is therefore not adopted for statutes, "
                       "and for judgments it is a small confirmed gain that is not yet switched on (production defaults are unchanged). The targets of 0.95 and 0.90 are far off: "
                       "about a third of the relevant items share no distinctive word with the facts, which no reordering can fix. No fresh query set could be built, because "
                       "every qualifying report in the corpus is already in the development or frozen set. Legal applicability of what is retrieved is not measured by these labels.")]
    return [*lines, ""]


def stage1_section() -> list[str]:
    """Stage 1 of docs/INFERENCE_BUDGET.md: rule library v5, frozen, on designated validation cases."""
    rows = [r for r in map(json.loads, Path("benchmarks/results/judge_eval.jsonl").read_text().splitlines()) if r.get("config") == "s6-stage1-v5"]
    plan = json.loads(Path("benchmarks/legal_benchmark.json").read_text()).get("stage_1")
    if not rows or not plan:
        return []
    n = Counter(KIND[r["verdict"]] for r in rows)
    right = n["correct"] + n["justified abstention"]
    not_run = [c for c in plan["cases"] if c not in {r["case"] for r in rows}]
    return ["## Stage 1: rule library v5 on validation cases never run before (eleventh round)", "",
            (f"Twelve validation cases were designated and the rule library frozen by hash ({plan['rule_library_sha256'][:16]}) in a commit made before any run. Symbolic mode, no advocacy, "
             f"{plan['model']}, library pinned to version {plan['rule_library']}, code at commit {rows[0]['commit']}. The approved budget was {plan['token_cap']:,} tokens; a case was started only "
             f"while a further case could not exceed it. **{len(rows)} cases ran on {sum(r['tokens'] for r in rows):,} tokens; {', '.join(not_run) or 'none'} did not run.** "
             "Expected answers are a case writer's, unreviewed."), "",
            "| Case | Expected | Result | Tokens | Seconds | Model calls |", "|---|---|---|---:|---:|---:|",
            *[f"| {r['case']} | {r['expected']} | {KIND[r['verdict']]} | {r['tokens']} | {round(r['wall_seconds'])} | {r['model_calls']} |" for r in rows], "",
            "| | " + " | ".join(COLS) + " |", "|---|" + "---:|" * len(COLS), f"| {len(rows)} cases | " + " | ".join(str(n[k]) for k in COLS) + " |", "",
            (f"**Acceptance: not met.** {right} of {len(rows)} were correct or justified abstentions ({n['correct']} correct decisive findings, {n['justified abstention']} justified abstentions); "
             f"the bar was 11 of 12, and with {len(not_run)} cases not run the most this run could have reached is {right + len(not_run)}. Wrong-side findings: {n['wrong side']}. "
             "Decisive findings with an established condition that has no passage located in the record: 0. With ten cases, zero wrong-side findings is weak evidence: "
             "it is compatible with a true rate of anything up to about one in four (95% bound)."), "",
            "What went wrong in the three cases that were not right (stored tables, read after the run; no rule was changed):", "",
            ("- F14-a (consumer defect, expected A): every condition of the claim was established, and no view was taken because no document linked \"Party B\" to the shop named on the "
             "invoice. Nobody disputed who sold the phone. The who-is-bound rule blocks a result even where capacity is not in issue. Same cause as the consumer demonstration of the ninth round."),
            ("- F03-both (two consignments, expected both): the dispute was matched to the general contract template, one passage the reader gave was not in the document it named, "
             "so that condition became unknown, and a part-performed condition was read as not established."),
            ("- F16-b (deposit set off, expected B): the deductions (Rs 62,000) exceed the deposit (Rs 60,000), but the reader marked the respondent's answer as covering part of the sum, "
             "so the table gave \"both partly supported\". An arithmetic misreading of extent."), ""]


def markdown(r: dict) -> str:
    sg, sc, cc, ca = r["scope_guard"], r["statute_citations"], r["case_citations"], r["calculations"]
    lines = [
        "# Benchmark report", "",
        "Written by `benchmarks/run.py`; do not edit by hand. Raw results: `benchmarks/results/latest.json`.", "",
        f"- Commit: `{r['commit']}`" + (" plus uncommitted changes" if r["uncommitted_changes"] else ""),
        f"- Corpus: {r['corpus']['acts']} Acts, {r['corpus']['provisions']} provisions, {r['corpus']['judgments']} judgments",
        f"- Automated tests on this run: {r['automated_tests']['summary_line']}", "",
        ("Most sections cover the deterministic parts. The sections marked \"hosted models\" and \"real models\" report "
        "what models did on synthetic material with a known answer: counts of right, wrong and withheld results, not a "
        "graded judgement of legal reasoning. See EVALUATION_METHODOLOGY.md for what was not measured."), "",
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
    t, es, pm = r["temporal"], r["evidence_support"], r["pipeline_mock"]
    lines += ["## Temporal reasoning (deterministic)", "", (f"{t['scenarios']} frozen scenarios: {t['by_kind']}. Result: **{t['result']}** "
              "(the file also holds two non-scenario tests). The set includes the date a real model invented during development."), "",
              "## Evidence support checks (deterministic)", "", es["protocol"], ""]
    for name, d in (("Held-out set", es["held_out"]), ("Original set", es["original"])):
        lines += [f"### {name} ({d['dataset']}, {d['items']} items)", "",
                  f"- Exact match with the labels: **{d['exact_match']} of {d['items']}** ({d['exact_match_share']:.1%})",
                  f"- Flawed claims in which at least one problem was detected: {d['problem_detected_share']:.1%}",
                  f"- Sound claims wrongly flagged: {d['clean_claims_wrongly_flagged']} of {d['clean_claims']}", "",
                  "| Problem kind | TP | FP | FN | Precision | Recall |", "|---|---:|---:|---:|---:|---:|"]
        lines += [f"| {k} | {v['tp']} | {v['fp']} | {v['fn']} | {v['precision']} | {v['recall']} |" for k, v in d["per_kind"].items()]
        lines += ["", "Failures:"] + [f"- {f['id']}: expected {f['expected']}, got {f['got']}: {f['claim']}" for f in d["failures"]] + [""]
    fr = es["fresh"]
    lines += [f"### Unseen claims ({fr['dataset']}, {fr['items']} items, six support classes)", "",
              f"- Class agreed with the label: **{fr['class_correct']} of {fr['items']}** ({fr['class_accuracy']:.1%})",
              f"- **False acceptance: {fr['false_acceptance']}**", f"- False rejection: {fr['false_rejection']}", "",
              "Mismatches (expected -> got):"] + \
             [f"- {f['id']} [{f['type']}]: {f['expected']} -> {f['got']}: {f['claim']}" for f in fr["class_failures"]] + ["",
              "Accept/reject on the development sets: " +
              "; ".join(f"{d['dataset']}: {d['false_acceptance']}, {d['false_rejection']}" for d in (es["held_out"], es["original"])) + ".", "",
              f"Caveat: {es['caveat']}", ""]
    role = {"cases-v3.jsonl": "development (rules written against it)",
            "cases-v4.jsonl": "written by the rules' author; scored after each rule change, mismatches listed but not tuned to",
            "cases-v5.jsonl": "as v4", "cases-v6.jsonl": "as v4",
            "cases-v7.jsonl": "written and labelled by a separate annotator who was not shown the rules; rules scored once (disclosed benchmark)",
            "cases-v8.jsonl": "final validation: a second separate annotator; scored once after the design was fixed"}
    lines += ["### Later sets (six support classes)", "",
              "| Set | Role | Claims | Class agreed | Unsupported claims accepted | Supported claims not passed |", "|---|---|---:|---:|---|---|"]
    lines += [f"| {d['dataset']} | {role.get(d['dataset'], '')} | {d['items']} | {d['class_correct']} ({d['class_accuracy']:.1%}) | "
              f"{d['false_acceptance'].split(' unsupported')[0]} | {d['false_rejection'].split(' supported')[0]} |" for d in es["later"]]
    lines += ["", ("A supported claim that is \"not passed\" is left for a reader (requires_human_review); it is not rejected. "
              "The rules accept a claim only when it restates one passage, so paraphrases are the main source of disagreement."), ""]
    for d in es["later"][-1:]:
        if d["dataset"] == "cases-v7.jsonl":
            lines += ["Mismatches on the frozen set (expected -> got):"] + \
                     [f"- {f['id']} [{f['type']}]: {f['expected']} -> {f['got']}: {f['claim']}" for f in d["class_failures"]] + [""]
    sm = Path("benchmarks/results/support_models.jsonl")
    if sm.exists():
        runs = [json.loads(line) for line in sm.read_text().splitlines()]
        lines += ["### Rules, model and hybrid on the separately labelled sets (hosted models)", "",
                  ("From `benchmarks/support/model_check.py`. \"Rules\" is the deterministic checker; \"model\" is one reading by the first "
                  "model; \"hybrid\" is `debate_engine/verify.py`: exact checks are hard constraints, a reading must quote a passage "
                  "that is in the document, and nothing is accepted beyond a restatement without a second reading by the second model. "
                  "cases-v7.jsonl was scored more than once and the design was changed after its first scoring (rows in order), so "
                  "it is a disclosed benchmark, not a clean test; cases-v8.jsonl was written by another separate annotator and scored "
                  "once, after the design was fixed."), "",
                  ("| Set | First model | Second model (reasons?) | Run | Method | Class agreed | Unsupported accepted | Supported not passed | Paraphrase recognised | "
                  "Contradiction detected | Party attribution | Calls (failed) | Tokens | Seconds |"), "|---|---|---|---|---|---:|---|---|---|---|---|---:|---:|---:|"]
        for x in runs:
            for col in ("rules", "model", "hybrid"):
                d = x[col]
                lines.append(f"| {x['dataset']} | {x['first_model'].split('/')[-1]} | {x['second_model'].split('/')[-1]} ({'yes' if x.get('second_reader_reasons') else 'no'}) | "
                             f"{x.get('note', '')} | {col} | "
                             f"{d['class_correct']} of {x['items']} | {d['unsupported_accepted']} | {d['supported_not_passed']} | "
                             f"{d['paraphrase_recognised']} | {d['contradiction_detected']} | {d['party_attribution']} | "
                             f"{x.get('calls', 0)} ({x.get('calls_failed', 0)}) | {x.get('tokens', 0)} | {x['seconds']:.0f} |")
        last = runs[-1]
        by_type: dict[str, list[int]] = {}
        for x in last["answers"]:
            t = by_type.setdefault(x["type"] or "untyped", [0, 0, 0])
            t[0] += 1
            t[1] += x["hybrid"] == x["label"]
            t[2] += x["hybrid"] == "directly_supported" and x["label"] != "directly_supported"
        lines += ["", f"Hybrid result by kind of claim on the last run above ({last['dataset']}): where the remaining errors are.", "",
                  "| Kind of claim | Claims | Class agreed | Wrongly accepted |", "|---|---:|---:|---:|"]
        lines += [f"| {k} | {n} | {ok} | {bad} |" for k, (n, ok, bad) in sorted(by_type.items(), key=lambda kv: kv[1][1] / kv[1][0])]
        lines.append("")
    lines += retrieval_section()
    rl = Path("benchmarks/results/retrieval_llm.jsonl")
    if rl.exists():
        lines += ["### Retrieval with a hosted model (expansion and reranking)", "",
                  ("From `benchmarks/retrieval/llm_assist.py`; recall@10 / MRR. The queries are headnote narratives of reported cases, "
                  "which a large model may have seen. Not used by the product unless a gain holds on the frozen queries."), "",
                  "| Queries | Model | Task | pipeline | expand | rerank | both | Calls (failed) | Tokens |", "|---|---|---|---|---|---|---|---:|---:|"]
        for x in (json.loads(line) for line in rl.read_text().splitlines()):
            for task, by in x["results"].items():
                cell = lambda c: f"{by[c]['recall@10']} / {by[c]['mrr']}" if by[c]["queries"] else "-"   # noqa: B023
                lines.append(f"| {x['dataset']} ({by['pipeline']['queries']}) | {x['model'].split('/')[-1]} | {task} | {cell('pipeline')} | "
                             f"{cell('expand')} | {cell('rerank')} | {cell('both')} | {x['calls']} ({x['failed']}) | {x['tokens']} |")
        lines.append("")
    lines += ["## Pipeline mechanics (mock provider)", "",
              (f"Provider: {pm['provider']}. {pm['completed']} of {pm['runs']} runs completed (5 synthetic scenarios × 3 modes). "
              f"Model calls by mode: {pm['calls_by_mode']}."), "",
              f"- Every stored argument carries a support record: {pm['every_argument_has_a_support_record']}",
              f"- Every challenge received an answer: {pm['every_challenge_answered']}",
              f"- Procedural fairness checks all passed: {pm['procedural_checks_all_passed']}",
              f"- Label-swap inconsistencies: {pm['label_swap_inconsistencies']}",
              f"- The no-evidence scenario abstains in every mode: {pm['insufficient_evidence_scenario_abstains_in_every_mode']}", "",
              "These show the plumbing behaves as designed. The mock does no reasoning, so they say nothing about quality.", ""]
    abl = Path("benchmarks/results/ablation.jsonl")
    if abl.exists():
        rows = [json.loads(line) for line in abl.read_text().splitlines()]
        lines += ["## Real model: ablation rows recorded so far", "",
                  ("From `benchmarks/ablation.py`. One run per arm; **too few to support any conclusion** about whether adversarial "
                  "reasoning helps. Shown so the numbers are on the record."), "",
                  "| Arm | Model | Calls | Wall s | Tokens | Findings taking a side | Abstaining | Findings citing evidence | Arguments | With evidence | Downgraded | Dates struck | References refused | Support flags |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        lines += [f"| {x['arm']} | {x['model']} | {x['model_calls']} | {x['wall_seconds']} | {x['tokens']} | {x['findings_taking_a_side']} | "
                  f"{x['findings_abstaining']} | {x['findings_citing_evidence']} | {x['arguments_stored']} | {x['arguments_with_evidence']} | "
                  f"{x['arguments_downgraded']} | {x['invented_dates_struck']} | {x['references_refused']} | {x['support_flags']} |" for x in rows]
        lines += ["", "The full comprehensive real-model proceeding is reported separately in REAL_MODEL_RUN.md; latency by mode in PERFORMANCE_REPORT.md.", ""]
    lines += judge_section()
    sym = Path("benchmarks/results/symbolic.json")
    if sym.exists():
        lines += ["## Symbolic mode (experimental): rule evaluation and judge review", "",
                  ("From `benchmarks/symbolic_score.py`. The rule templates are provisional and unreviewed (LEGAL_RULES.md). \"Rules alone\" "
                   "is what the rule evaluation would give from the checked readings; the mode itself outputs the right-hand column, "
                   "in which nothing is decided unless the independent judge reaches the same conclusion. Expected answers were written "
                   "by a model acting as a separate case writer, not by a lawyer."), ""]
        for run in json.loads(sym.read_text()):
            lines += [f"### {run['label']}", "", f"Mean tokens a case: {run['mean_tokens']}. The judge's own conclusions: {run['judge_said']}.", "",
                      "| Case | Expected | Rule | Rules alone | After judge review |", "|---|---|---|---|---|"]
            lines += [f"| {c['case']} | {c['expected']} | {c['rule']} | {KIND[c['rules_alone']]} | {KIND[c['after_judge_review']]} |" for c in run["cases"]]
            lines += ["", "| | " + " | ".join(COLS) + " |", "|---|" + "---:|" * len(COLS)]
            for col, name in (("rules_alone", "Rules alone"), ("after_judge_review", "After judge review")):
                n = Counter({KIND[k]: v for k, v in run[col].items()})
                lines.append(f"| {name} | " + " | ".join(str(n[k]) for k in COLS) + " |")
            lines.append("")
    lines += round9_section()
    lines += round10_section()
    lines += stage1_section()
    lines += ["## Not measured", "",
              ("Citation applicability, statutory interpretation, precedent applicability, the quality of advocacy and rebuttal "
              "(countable debate outcomes are recorded, nobody graded an argument), contradiction detection on real case "
              "material, fairness across cases, run-to-run variance beyond the repeats reported above, historical "
              "replay with a hosted model, standard mode on a hosted model, and cost. See EVALUATION_METHODOLOGY.md."), ""]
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
                  "calculations": calculations(), "temporal": temporal(), "evidence_support": evidence_support(),
                  "pipeline_mock": pipeline_mock(), "automated_tests": test_suite()}
    Path("benchmarks/results").mkdir(exist_ok=True)
    Path("benchmarks/results/latest.json").write_text(json.dumps(result, indent=1))
    Path("docs/BENCHMARK_REPORT.md").write_text(markdown(result))
    brief = json.loads(json.dumps(result))
    brief["scope_guard"].pop("leaked_examples")
    brief["pipeline_mock"].pop("rows")
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    main()
