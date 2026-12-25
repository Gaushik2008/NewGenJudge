# Benchmark report

Written by `benchmarks/run.py`; do not edit by hand. Raw results: `benchmarks/results/latest.json`.

- Commit: `328c395f4363b6b820c1a473f68fab475c8ce980` plus uncommitted changes
- Corpus: 22 Acts, 1882 provisions, 619 judgments
- Automated tests on this run: 500 passed, 2 warnings in 322.77s (0:05:22)

These figures cover the deterministic parts only. Nothing here measures the quality of any model's legal reasoning; see EVALUATION_METHODOLOGY.md for what was not measured.

## Statute citation verification

Real citations are every alphanumeric section number of every Act in the corpus. Fabricated ones use section numbers the Act lacks, real titles with a wrong year, and invented Acts.

| | Count |
|---|---:|
| Real citations | 1881 |
| Real citations accepted | 1881 |
| Fabricated citations | 1254 |
| Fabricated citations accepted as verified (false accepts) | 0 |

Caveat: One citation phrasing per item. Detection means 'not marked verified'; it does not cover citations written in a form the parser does not recognise at all.

## Case citation resolution

998 of 998 real citations (SCR and neutral, 619 judgments) resolved to the right report. 0 of 31 invented citations resolved to anything.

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

261 frozen scenarios: {'parse': 132, 'convention': 24, 'invalid': 9, 'two_digit_year': 4, 'no_date': 7, 'role': 18, 'scrub': 22, 'limitation': 18, 'limitation_future': 1, 'eligibility': 6, 'commencement': 16, 'transitional_evidence_law': 4}. Result: **263 passed in 1.01s** (the file also holds two non-scenario tests). The set includes the date a real model invented during development.

## Evidence support checks (deterministic)

Three sets. cases.jsonl and cases-test.jsonl are development sets: every mismatch in them was read and the rules were changed in response (cases-test.jsonl stood at 57 of 69 before). cases-v2.jsonl (52 claims on nine new documents, labelled with one of six support classes) was written before those rule changes and scored once afterwards: **41 of 52, with 5 of 35 unsupported claims accepted. That first score is the only measurement of unseen claims.** Rules were then changed again because the demonstration case exposed three false rejections (a clause split at "Rs.", an exemption read as a contradiction, a duration read as a count); the figure below is the set's score after those changes and is a development figure. All three were written and labelled by the system's authors; no independent annotator has reviewed any label.

### Held-out set (cases-test.jsonl, 69 items)

- Exact match with the labels: **64 of 69** (92.8%)
- Flawed claims in which at least one problem was detected: 100.0%
- Sound claims wrongly flagged: 0 of 20

| Problem kind | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| ambiguity_ignored | 2 | 2 | 0 | 0.5 | 1.0 |
| citation_does_not_address_claim | 6 | 1 | 0 | 0.857 | 1.0 |
| condition_omitted | 5 | 1 | 0 | 0.833 | 1.0 |
| contradictory_evidence | 2 | 0 | 0 | 1.0 | 1.0 |
| date_mismatch | 5 | 1 | 0 | 0.833 | 1.0 |
| disputed_evidence | 3 | 0 | 0 | 1.0 | 1.0 |
| misquotation | 4 | 0 | 0 | 1.0 | 1.0 |
| negation_mismatch | 9 | 0 | 0 | 1.0 | 1.0 |
| overstated_payment | 4 | 0 | 0 | 1.0 | 1.0 |
| selective_quotation | 3 | 0 | 0 | 1.0 | 1.0 |
| unsupported_figure | 4 | 0 | 0 | 1.0 | 1.0 |
| unsupported_inference | 4 | 0 | 0 | 1.0 | 1.0 |

Failures:
- X022: expected ['negation_mismatch'], got ['ambiguity_ignored', 'negation_mismatch']: An extension was agreed on the call of 14 February 2026.
- X031: expected ['condition_omitted'], got ['ambiguity_ignored', 'condition_omitted']: The supplier said it would deliver earlier.
- X054: expected ['citation_does_not_address_claim'], got ['citation_does_not_address_claim', 'date_mismatch']: The tenant vacated the flat on 31 August 2026.
- X061: expected ['ambiguity_ignored'], got ['ambiguity_ignored', 'condition_omitted']: The supplier promised to deliver earlier.
- X065: expected ['unsupported_inference'], got ['citation_does_not_address_claim', 'unsupported_inference']: The discussion of an extension proves that the buyer waived the delivery date.

### Original set (cases.jsonl, 32 items)

- Exact match with the labels: **29 of 32** (90.6%)
- Flawed claims in which at least one problem was detected: 100.0%
- Sound claims wrongly flagged: 1 of 10

| Problem kind | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| citation_does_not_address_claim | 6 | 1 | 0 | 0.857 | 1.0 |
| contradictory_evidence | 2 | 0 | 0 | 1.0 | 1.0 |
| disputed_evidence | 3 | 0 | 0 | 1.0 | 1.0 |
| misquotation | 6 | 0 | 0 | 1.0 | 1.0 |
| selective_quotation | 2 | 0 | 0 | 1.0 | 1.0 |
| unsupported_figure | 7 | 0 | 0 | 1.0 | 1.0 |

Failures:
- S06: expected [], got ['condition_omitted']: The security deposit of Rs. 60,000 is refundable within 15 days of vacating.
- S24: expected ['unsupported_figure'], got ['condition_omitted', 'unsupported_figure']: The security deposit under the rental agreement was Rs. 90,000.
- S30: expected ['misquotation', 'unsupported_figure'], got ['citation_does_not_address_claim', 'misquotation', 'unsupported_figure']: The warranty promises "lifetime replacement of the whole machine" and a refund of Rs. 32,000.

### Unseen claims (cases-v2.jsonl, 52 items, six support classes)

- Class agreed with the label: **40 of 52** (76.9%)
- **False acceptance: 5 of 35 unsupported claims passed as directly supported**
- False rejection: 3 of 17 supported claims not passed

Mismatches (expected -> got):
- N10 [supported_negative]: directly_supported -> partially_supported: The supplier's email says it is not an admission of liability.
- N11 [supported]: directly_supported -> requires_human_review: Two payments were received: Rs. 10,00,000 and Rs. 8,00,000.
- N21 [ambiguity]: ambiguous -> partially_supported: Lotus Cafe said it would accept the design.
- N22 [ambiguity]: ambiguous -> contradicted: The supplier has agreed to issue a credit note for the wet bales.
- N23 [conditional_obligation]: partially_supported -> directly_supported: Either party may terminate the service agreement at any time.
- N27 [conditional_obligation]: insufficient_evidence -> directly_supported: The Designer delivered the final files within 45 days of receiving the advance.
- N30 [numerical]: contradicted -> directly_supported: The balance outstanding on 30 June 2026 was Rs. 4,40,000.
- N31 [numerical_derived]: directly_supported -> insufficient_evidence: The total price of the 200 bales ordered is Rs. 36,00,000.
- N33 [partial_payment]: partially_supported -> insufficient_evidence: The Buyer has paid the full price of the bales delivered.
- N35 [partial_payment]: partially_supported -> directly_supported: All 200 bales were delivered.
- N36 [entity]: contradicted -> directly_supported: The landlord wrote that the keys were handed over to the watchman.
- N52 [ambiguity]: ambiguous -> contradicted: The supplier confirmed a credit note of Rs. 1,00,000.

Accept/reject on the development sets: cases-test.jsonl: 0 of 49 unsupported claims passed as directly supported, 0 of 20 supported claims not passed; cases.jsonl: 0 of 22 unsupported claims passed as directly supported, 1 of 10 supported claims not passed.

Caveat: Short synthetic claims. The checks are lexical and rule-based: they catch claims that plainly misstate a document and cannot confirm that a citation is legally sufficient. Targets of 95% and 98%: not met on unseen claims.

## Legal retrieval

Labels nobody on this project wrote: the provisions a Supreme Court reporter's headnote names, and the earlier corpus judgments a report cites. Query: the headnote's account of the facts with Act names and section numbers removed (for held-out judgment queries, the opening paragraphs of the judgment without sentences naming a case). "bm25" is the retrieval before this work; "pipeline" is what the product now calls. The frozen set was never read or tuned against and was scored once per corpus build. Recall against proxy labels is a lower bound. Semantic retrieval stays off: on the first 50 queries it was worse than BM25 and nothing since has shown otherwise.

| Set | Task | Method | Queries | Recall@5 | Recall@10 | Precision@5 | MRR | nDCG@10 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| frozen | statutes | bm25 | 25 | 0.1 | 0.22 | 0.024 | 0.071 | 0.101 |
| frozen | statutes | pipeline | 25 | 0.36 | 0.48 | 0.08 | 0.235 | 0.277 |
| frozen | judgments | bm25 | 25 | 0.242 | 0.396 | 0.088 | 0.276 | 0.267 |
| frozen | judgments | pipeline | 25 | 0.296 | 0.449 | 0.12 | 0.313 | 0.305 |
| dev | statutes | bm25 | 63 | 0.247 | 0.366 | 0.067 | 0.23 | 0.246 |
| dev | statutes | pipeline | 63 | 0.476 | 0.611 | 0.121 | 0.332 | 0.388 |
| dev | judgments | bm25 | 30 | 0.337 | 0.393 | 0.1 | 0.241 | 0.26 |
| dev | judgments | pipeline | 30 | 0.405 | 0.46 | 0.113 | 0.3 | 0.322 |

Targets of 85% (statutes) and 80% (judgments) recall@10: **not met**. The frozen sets are small (see the query counts), so each figure moves by several points with one query.

## Pipeline mechanics (mock provider)

Provider: mock-extractive-v1 (deterministic; measures plumbing, not reasoning). 15 of 15 runs completed (5 synthetic scenarios × 3 modes). Model calls by mode: {'express': [5], 'standard': [9], 'comprehensive': [19, 23]}.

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
| baseline | ngj-qwen3.5-4b-16k:latest | 4 | 601.6 | 13615 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| express | ngj-qwen3.5-4b-16k:latest | 7 | 4406.1 | 26310 | 1 | 3 | 4 | 8 | 8 | 4 | 0 | 0 | 4 |
| standard | ngj-qwen3.5-4b-16k:latest | 11 | 6125.1 | 51648 | 1 | 3 | 4 | 26 | 26 | 16 | 1 | 0 | 19 |

The full comprehensive real-model proceeding is reported separately in REAL_MODEL_RUN.md; latency by mode in PERFORMANCE_REPORT.md.

## Not measured

Citation applicability, reasoning quality, contradiction detection on real case material, fairness across cases, historical replay performance with a real model, hosted-provider latency and cost. See EVALUATION_METHODOLOGY.md.
