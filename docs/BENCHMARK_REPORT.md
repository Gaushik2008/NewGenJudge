# Benchmark report

Written by `benchmarks/run.py`; do not edit by hand. Raw results: `benchmarks/results/latest.json`.

- Commit: `c6f7efdf402a9f195cb07a520ad34a3ff7544c60` plus uncommitted changes
- Corpus: 20 Acts, 1817 provisions, 20 judgments
- Automated tests on this run: 433 passed in 142.21s (0:02:22)

These figures cover the deterministic parts only. Nothing here measures the quality of any model's legal reasoning; see EVALUATION_METHODOLOGY.md for what was not measured.

## Statute citation verification

Real citations are every alphanumeric section number of every Act in the corpus. Fabricated ones use section numbers the Act lacks, real titles with a wrong year, and invented Acts.

| | Count |
|---|---:|
| Real citations | 1816 |
| Real citations accepted | 1816 |
| Fabricated citations | 1158 |
| Fabricated citations accepted as verified (false accepts) | 0 |

Caveat: One citation phrasing per item. Detection means 'not marked verified'; it does not cover citations written in a form the parser does not recognise at all.

## Case citation resolution

40 of 40 real citations (SCR and neutral, 20 judgments) resolved to the right report. 0 of 31 invented citations resolved to anything.

## Money arithmetic

Seeded random inputs checked against exact rational arithmetic computed separately.

- Simple interest: 5000 of 5000 within half a paisa of the exact value.
- Outstanding principal: 5000 of 5000 exact.

## Civil scope guard

57 hand-written descriptions: {'criminal_rejected': 20, 'mixed_requires_review': 10, 'supported_civil': 15, 'extended_civil': 7, 'unclear': 5}.

| Class | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| criminal_rejected | 20 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| extended_civil | 7 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| mixed_requires_review | 10 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| supported_civil | 15 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| unclear | 5 | 0 | 0 | 1.0 | 1.0 | 1.0 |

Criminal or mixed descriptions allowed into the pipeline: **0**. Civil category correct: 22 of 22.

Caveat: Hand-written set by the system's authors, who also wrote the rules. It measures regressions, not real-world accuracy.

## Temporal reasoning (deterministic)

261 frozen scenarios: {'parse': 132, 'convention': 24, 'invalid': 9, 'two_digit_year': 4, 'no_date': 7, 'role': 18, 'scrub': 22, 'limitation': 18, 'limitation_future': 1, 'eligibility': 6, 'commencement': 16, 'transitional_evidence_law': 4}. Result: **263 passed in 5.27s** (the file also holds two non-scenario tests). The set includes the date a real model invented during development.

## Evidence support checks (deterministic)

32 hand-labelled claim/document pairs. Exact match with the labels: **30 of 32**. Supported claims wrongly flagged: 0 of 10.

| Problem kind | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| misquotation | 6 | 0 | 0 | 1.0 | 1.0 |
| selective_quotation | 1 | 0 | 1 | 1.0 | 0.5 |
| unsupported_figure | 7 | 0 | 0 | 1.0 | 1.0 |
| citation_does_not_address_claim | 6 | 1 | 0 | 0.8571 | 1.0 |
| disputed_evidence | 3 | 0 | 0 | 1.0 | 1.0 |
| contradictory_evidence | 2 | 0 | 0 | 1.0 | 1.0 |

Failures:
- S21: expected ['selective_quotation'], got []: The rental agreement makes the security deposit "refundable within 15 days of vacating" in full.
- S30: expected ['misquotation', 'unsupported_figure'], got ['citation_does_not_address_claim', 'misquotation', 'unsupported_figure']: The warranty promises "lifetime replacement of the whole machine" and a refund of Rs. 32,000.

Caveat: Short synthetic claims written by the system's authors. The checks are lexical: they catch citations that plainly do not fit and cannot confirm that a citation is legally sufficient.

## Pipeline mechanics (mock provider)

Provider: mock-extractive-v1 (deterministic; measures plumbing, not reasoning). 15 of 15 runs completed (5 synthetic scenarios × 3 modes). Model calls by mode: {'express': [4], 'standard': [8], 'comprehensive': [17, 21]}.

- Every stored argument carries a support record: True
- Every challenge received an answer: True
- Procedural fairness checks all passed: True
- Label-swap inconsistencies: 0
- The no-evidence scenario abstains in every mode: True

These show the plumbing behaves as designed. The mock does no reasoning, so they say nothing about quality.

## Real model: ablation rows recorded so far

From `benchmarks/ablation.py`. One run per arm; **too few to support any conclusion** about whether adversarial reasoning helps. Shown so the numbers are on the record.

| Arm | Model | Calls | Wall s | Tokens | Findings taking a side | Abstaining | Findings citing evidence | Arguments | With evidence | Downgraded | Dates struck | References refused | Support flags |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | ngj-qwen3.5-4b-16k:latest | 2 | 231.0 | 5728 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| express | ngj-qwen3.5-4b-16k:latest | 4 | 574.3 | 14401 | 0 | 3 | 0 | 6 | 6 | 2 | 0 | 0 | 2 |

The full comprehensive real-model proceeding is reported separately in REAL_MODEL_RUN.md; latency by mode in PERFORMANCE_REPORT.md.

## Not measured

Citation applicability, reasoning quality, contradiction detection on real case material, fairness across cases, historical replay performance with a real model, hosted-provider latency and cost. See EVALUATION_METHODOLOGY.md.
