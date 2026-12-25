# Evaluation methodology

## What is measured, and how

| Area | Data | Method | Where |
|---|---|---|---|
| Statute citation verification | Every section of every Act in the corpus (real) plus generated fabrications: section numbers the Act lacks, real titles with a wrong year, five invented Acts | A citation counts as accepted only if the verifier marks it `verified` | `benchmarks/run.py` |
| Case citation resolution | Both citations of each corpus judgment; invented SCR and INSC citations | Must resolve to the right report / to nothing | `benchmarks/run.py` |
| Money arithmetic | 5,000 seeded random interest cases, 5,000 outstanding-principal cases | Compared with exact rational arithmetic computed separately | `benchmarks/run.py` |
| Civil scope guard | 57 hand-written descriptions in five classes | Precision and recall per class; count of criminal or mixed items let through | `benchmarks/security/scope_guard.jsonl` |
| Temporal reasoning | 261 frozen scenarios, expected values computed independently of the engine | Pass/fail per scenario | `benchmarks/temporal/` |
| Evidence support checks | 32 hand-labelled claim/document pairs | Precision and recall per problem kind; exact-match count; failures listed | `benchmarks/support/` |
| Pipeline mechanics | 5 demo scenarios × 3 modes with the mock provider | Completion, support record on every argument, every challenge answered, abstention on the no-evidence scenario | `benchmarks/run.py` |
| Real model | 3 recorded proceedings (comprehensive, express, baseline) | Reported from their traces, not scored | `docs/REAL_MODEL_RUN.md` |
| Access control, isolation, pipeline behaviour | Automated tests | Pass/fail | `tests/` |

Run `uv run python benchmarks/run.py`; it writes `benchmarks/results/latest.json` with the commit it ran on.

## What is not measured

- **Quality of legal reasoning** by any model. No lawyer has graded any output.
- **Comparative baselines and ablations at a meaningful scale.** `benchmarks/ablation.py` runs a single-model baseline and the adversarial arms on the same scenario and records countable differences. It was run once per arm for baseline and express on a small local model (rows in `benchmarks/results/ablation.jsonl`). That is an existence proof of the harness, not evidence about the architecture. Module-by-module ablations (without ReverseTrial, without the stress test, …) and human grading were not done. No claim is made that this architecture outperforms any other system or model.
- **Contradiction and unsupported-conclusion detection in real case material.** The labelled support set covers figure contradictions and unsupported claims on short synthetic text only.
- **Citation applicability** (whether a real, verified authority actually governs the dispute). Only relevance by word overlap is checked; applicability needs a lawyer.
- **Historical replay at scale.** One packet exists.
- **Fairness across identities.** Names are masked before any model sees the record, and a label-swap test runs per proceeding, but no dataset-level fairness study was done.

## Dataset hygiene

All benchmark inputs are either generated from the public corpus or hand-written synthetic text. There is no train/validation/frozen split because nothing is trained or tuned on them; the scope set was written by the same people as the rules, so it detects regressions and says little about real-world accuracy.

## Brief targets versus actual

| Target in the brief | Actual |
|---|---|
| 500+ verified judgments | 20 |
| 200+ temporal scenarios | 261 |
| 1,000+ synthetic civil scenarios | 5 demo scenarios |
| 2,000+ citation tests | 2,974 statute + 71 case citation checks |
| 5,000+ evidence verification tests | 14 automated evidence tests |
| 50+ replay scenarios | 2 |
| 100+ ReverseTrial / reconsideration scenarios | exercised in tests and demos only |
| Fabricated citation detection 100% | 100% on the generated set (see caveats in the results file) |
| Deterministic calculations 100% | 100% on 10,000 seeded cases |
| Criminal scope rejection 100% | 100% on 30 hand-written criminal/mixed items |
| Cross-user access prevention 100% | all access-control tests pass |
| Contradiction / unsupported-conclusion detection 95%+ | not measured |
