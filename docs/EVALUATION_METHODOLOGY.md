# Evaluation methodology

## What is measured, and how

| Area | Data | Method | Where |
|---|---|---|---|
| Statute citation verification | Every section of every Act in the corpus (real) plus generated fabrications: section numbers the Act lacks, real titles with a wrong year, five invented Acts | A citation counts as accepted only if the verifier marks it `verified` | `benchmarks/run.py` |
| Case citation resolution | Both citations of each corpus judgment; invented SCR and INSC citations | Must resolve to the right report / to nothing | `benchmarks/run.py` |
| Money arithmetic | 5,000 seeded random interest cases, 5,000 outstanding-principal cases | Compared with exact rational arithmetic computed separately | `benchmarks/run.py` |
| Civil scope guard | 57 hand-written descriptions in five classes | Precision and recall per class; count of criminal or mixed items let through | `benchmarks/security/scope_guard.jsonl` |
| Access control, isolation, pipeline behaviour | Automated tests | Pass/fail | `tests/` |

Run `uv run python benchmarks/run.py`; it writes `benchmarks/results/latest.json` with the commit it ran on.

## What is not measured

- **Quality of legal reasoning** by any model. No lawyer has graded any output.
- **Comparative baselines and ablations** (single model, single-model RAG, debate without verification, with ReverseTrial, full system). These need many real-model runs and human grading; with only a small CPU-only local model available they were not run. No claim is made that this architecture outperforms any other system or model.
- **Contradiction and unsupported-conclusion detection rates.** No labelled dataset exists for them.
- **Historical replay at scale.** One packet exists.
- **Fairness across identities.** Names are masked before any model sees the record, and a label-swap test runs per proceeding, but no dataset-level fairness study was done.

## Dataset hygiene

All benchmark inputs are either generated from the public corpus or hand-written synthetic text. There is no train/validation/frozen split because nothing is trained or tuned on them; the scope set was written by the same people as the rules, so it detects regressions and says little about real-world accuracy.

## Brief targets versus actual

| Target in the brief | Actual |
|---|---|
| 500+ verified judgments | 20 |
| 1,000+ synthetic civil scenarios | 5 demo scenarios |
| 2,000+ citation tests | 2,974 statute + 71 case citation checks |
| 5,000+ evidence verification tests | 14 automated evidence tests |
| 50+ replay scenarios | 1 |
| 100+ ReverseTrial / reconsideration scenarios | exercised in tests and demos only |
| Fabricated citation detection 100% | 100% on the generated set (see caveats in the results file) |
| Deterministic calculations 100% | 100% on 10,000 seeded cases |
| Criminal scope rejection 100% | 100% on 30 hand-written criminal/mixed items |
| Cross-user access prevention 100% | all access-control tests pass |
| Contradiction / unsupported-conclusion detection 95%+ | not measured |
