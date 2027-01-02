# Benchmark report

Written by `benchmarks/run.py`; do not edit by hand. Raw results: `benchmarks/results/latest.json`.

- Commit: `7acd36b59c1a32e8291f626dd1267ead7a17d97d`
- Corpus (running system, built from legal_data/statutes + legal_data/constitution + legal_data/judgments): 23 Acts, 1,895 provisions (1,882 with text), 12,076 judgment pages, 620 judgments
- Automated tests on this run: 574 passed, 2 warnings in 431.47s (0:07:11)

Most sections cover the deterministic parts. The sections marked "hosted models" and "real models" report what models did on synthetic material with a known answer: counts of right, wrong and withheld results, not a graded judgement of legal reasoning. See EVALUATION_METHODOLOGY.md for what was not measured.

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

261 frozen scenarios: {'parse': 132, 'convention': 24, 'invalid': 9, 'two_digit_year': 4, 'no_date': 7, 'role': 18, 'scrub': 22, 'limitation': 18, 'limitation_future': 1, 'eligibility': 6, 'commencement': 16, 'transitional_evidence_law': 4}. Result: **263 passed in 1.72s** (the file also holds two non-scenario tests). The set includes the date a real model invented during development.

## Evidence support checks (deterministic)

Three sets. cases.jsonl and cases-test.jsonl are development sets: every mismatch in them was read and the rules were changed in response (cases-test.jsonl stood at 57 of 69 before). cases-v2.jsonl (52 claims on nine new documents, labelled with one of six support classes) was written before those rule changes and scored once afterwards: **41 of 52, with 5 of 35 unsupported claims accepted. That first score is the only measurement of unseen claims.** Rules were then changed again because the demonstration case exposed three false rejections (a clause split at "Rs.", an exemption read as a contradiction, a duration read as a count); the figure below is the set's score after those changes and is a development figure. All three were written and labelled by the system's authors; no independent annotator has reviewed any label.

### Held-out set (cases-test.jsonl, 69 items)

- Exact match with the labels: **63 of 69** (91.3%)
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
| overstated_payment | 4 | 1 | 0 | 0.8 | 1.0 |
| selective_quotation | 3 | 0 | 0 | 1.0 | 1.0 |
| unsupported_figure | 4 | 0 | 0 | 1.0 | 1.0 |
| unsupported_inference | 4 | 0 | 0 | 1.0 | 1.0 |

Failures:
- X022: expected ['negation_mismatch'], got ['ambiguity_ignored', 'negation_mismatch']: An extension was agreed on the call of 14 February 2026.
- X031: expected ['condition_omitted'], got ['ambiguity_ignored', 'condition_omitted']: The supplier said it would deliver earlier.
- X036: expected ['date_mismatch'], got ['date_mismatch', 'overstated_payment']: The cartons were received on 20 June 2026.
- X054: expected ['citation_does_not_address_claim'], got ['citation_does_not_address_claim', 'date_mismatch']: The tenant vacated the flat on 31 August 2026.
- X061: expected ['ambiguity_ignored'], got ['ambiguity_ignored', 'condition_omitted']: The supplier promised to deliver earlier.
- X065: expected ['unsupported_inference'], got ['citation_does_not_address_claim', 'unsupported_inference']: The discussion of an extension proves that the buyer waived the delivery date.

### Original set (cases.jsonl, 32 items)

- Exact match with the labels: **28 of 32** (87.5%)
- Flawed claims in which at least one problem was detected: 100.0%
- Sound claims wrongly flagged: 2 of 10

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
- S09: expected [], got ['condition_omitted']: Unpaid rent may be deducted from the refundable security deposit under the rental agreement.
- S24: expected ['unsupported_figure'], got ['condition_omitted', 'unsupported_figure']: The security deposit under the rental agreement was Rs. 90,000.
- S30: expected ['misquotation', 'unsupported_figure'], got ['citation_does_not_address_claim', 'misquotation', 'unsupported_figure']: The warranty promises "lifetime replacement of the whole machine" and a refund of Rs. 32,000.

### Unseen claims (cases-v2.jsonl, 52 items, six support classes)

- Class agreed with the label: **40 of 52** (76.9%)
- **False acceptance: 0 of 35 unsupported claims passed as directly supported**
- False rejection: 6 of 17 supported claims not passed

Mismatches (expected -> got):
- N03 [supported]: directly_supported -> requires_human_review: The storekeeper remarked that 20 bales were short and 6 bales were wet.
- N06 [supported_negative]: directly_supported -> requires_human_review: The landlord has not replied to the legal notice.
- N10 [supported_negative]: directly_supported -> partially_supported: The supplier's email says it is not an admission of liability.
- N11 [supported]: directly_supported -> requires_human_review: Two payments were received: Rs. 10,00,000 and Rs. 8,00,000.
- N13 [supported]: directly_supported -> requires_human_review: Further revisions beyond two rounds are charged at Rs. 2,500 per round.
- N21 [ambiguity]: ambiguous -> partially_supported: Lotus Cafe said it would accept the design.
- N22 [ambiguity]: ambiguous -> contradicted: The supplier has agreed to issue a credit note for the wet bales.
- N31 [numerical_derived]: directly_supported -> requires_human_review: The total price of the 200 bales ordered is Rs. 36,00,000.
- N33 [partial_payment]: partially_supported -> insufficient_evidence: The Buyer has paid the full price of the bales delivered.
- N35 [partial_payment]: partially_supported -> contradicted: All 200 bales were delivered.
- N51 [misquotation]: insufficient_evidence -> contradicted: The email says "we accept the design unconditionally".
- N52 [ambiguity]: ambiguous -> contradicted: The supplier confirmed a credit note of Rs. 1,00,000.

Accept/reject on the development sets: cases-test.jsonl: 0 of 49 unsupported claims passed as directly supported, 6 of 20 supported claims not passed; cases.jsonl: 0 of 22 unsupported claims passed as directly supported, 8 of 10 supported claims not passed.

Caveat: Short synthetic claims. The checks are lexical and rule-based: they catch claims that plainly misstate a document and cannot confirm that a citation is legally sufficient. Targets of 95% and 98%: not met on unseen claims.

### Later sets (six support classes)

| Set | Role | Claims | Class agreed | Unsupported claims accepted | Supported claims not passed |
|---|---|---:|---:|---|---|
| cases-v3.jsonl | development (rules written against it) | 50 | 43 (86.0%) | 0 of 35 | 5 of 15 |
| cases-v4.jsonl | written by the rules' author; scored after each rule change, mismatches listed but not tuned to | 48 | 29 (60.4%) | 0 of 30 | 8 of 18 |
| cases-v5.jsonl | as v4 | 42 | 25 (59.5%) | 0 of 27 | 8 of 15 |
| cases-v6.jsonl | as v4 | 38 | 30 (78.9%) | 0 of 24 | 3 of 14 |
| cases-v7.jsonl | written and labelled by a separate annotator who was not shown the rules; rules scored once (disclosed benchmark) | 100 | 38 (38.0%) | 1 of 65 | 27 of 35 |
| cases-v8.jsonl | final validation: a second separate annotator; scored once after the design was fixed | 100 | 38 (38.0%) | 2 of 65 | 25 of 35 |

A supported claim that is "not passed" is left for a reader (requires_human_review); it is not rejected. The rules accept a claim only when it restates one passage, so paraphrases are the main source of disagreement.

### Rules, model and hybrid on the separately labelled sets (hosted models)

From `benchmarks/support/model_check.py`. "Rules" is the deterministic checker; "model" is one reading by the first model; "hybrid" is `debate_engine/verify.py`: exact checks are hard constraints, a reading must quote a passage that is in the document, and nothing is accepted beyond a restatement without a second reading by the second model. cases-v7.jsonl was scored more than once and the design was changed after its first scoring (rows in order), so it is a disclosed benchmark, not a clean test; cases-v8.jsonl was written by another separate annotator and scored once, after the design was fixed.

| Set | First model | Second model (reasons?) | Run | Method | Class agreed | Unsupported accepted | Supported not passed | Paraphrase recognised | Contradiction detected | Party attribution | Calls (failed) | Tokens | Seconds |
|---|---|---|---|---|---:|---|---|---|---|---|---:|---:|---:|
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | first design: a second reading only where a rule objected | rules | 38 of 100 | 1 of 65 | 27 of 35 | 5 of 24 | 7 of 18 | 0 of 11 | 108 (0) | 75718 | 545 |
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | first design: a second reading only where a rule objected | model | 52 of 100 | 19 of 65 | 4 of 35 | 21 of 24 | 16 of 18 | 9 of 11 | 108 (0) | 75718 | 545 |
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | first design: a second reading only where a rule objected | hybrid | 61 of 100 | 10 of 65 | 10 of 35 | 16 of 24 | 16 of 18 | 9 of 11 | 108 (0) | 75718 | 545 |
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | second reading before any acceptance beyond a restatement | rules | 38 of 100 | 1 of 65 | 27 of 35 | 5 of 24 | 7 of 18 | 0 of 11 | 133 (0) | 96083 | 589 |
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | second reading before any acceptance beyond a restatement | model | 51 of 100 | 21 of 65 | 3 of 35 | 22 of 24 | 15 of 18 | 9 of 11 | 133 (0) | 96083 | 589 |
| cases-v7.jsonl | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-super-vl-120b-a12b (no) | second reading before any acceptance beyond a restatement | hybrid | 68 of 100 | 5 of 65 | 9 of 35 | 17 of 24 | 18 of 18 | 10 of 11 | 133 (0) | 96083 | 589 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (no) | as the row above, larger model reads first | rules | 38 of 100 | 1 of 65 | 27 of 35 | 5 of 24 | 7 of 18 | 0 of 11 | 129 (0) | 91847 | 564 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (no) | as the row above, larger model reads first | model | 73 of 100 | 16 of 65 | 0 of 35 | 24 of 24 | 18 of 18 | 11 of 11 | 129 (0) | 91847 | 564 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (no) | as the row above, larger model reads first | hybrid | 81 of 100 | 5 of 65 | 4 of 35 | 20 of 24 | 18 of 18 | 11 of 11 | 129 (0) | 91847 | 564 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | second reader reasons before answering; the system clock was stepped forward 19,800 s during the run, subtracted from the seconds | rules | 38 of 100 | 1 of 65 | 27 of 35 | 5 of 24 | 7 of 18 | 0 of 11 | 128 (0) | 138381 | 506 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | second reader reasons before answering; the system clock was stepped forward 19,800 s during the run, subtracted from the seconds | model | 72 of 100 | 16 of 65 | 0 of 35 | 24 of 24 | 18 of 18 | 11 of 11 | 128 (0) | 138381 | 506 |
| cases-v7.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | second reader reasons before answering; the system clock was stepped forward 19,800 s during the run, subtracted from the seconds | hybrid | 83 of 100 | 0 of 65 | 5 of 35 | 20 of 24 | 18 of 18 | 10 of 11 | 128 (0) | 138381 | 506 |
| cases-v8.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | final validation, same configuration as the row above; scored once | rules | 36 of 100 | 2 of 65 | 27 of 35 | 3 of 24 | 6 of 19 | 4 of 11 | 124 (0) | 115483 | 830 |
| cases-v8.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | final validation, same configuration as the row above; scored once | model | 74 of 100 | 9 of 65 | 0 of 35 | 24 of 24 | 17 of 19 | 9 of 11 | 124 (0) | 115483 | 830 |
| cases-v8.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) | final validation, same configuration as the row above; scored once | hybrid | 77 of 100 | 1 of 65 | 4 of 35 | 21 of 24 | 18 of 19 | 10 of 11 | 124 (0) | 115483 | 830 |
| cases-v9.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) |  | rules | 37 of 100 | 1 of 65 | 28 of 35 | 4 of 24 | 8 of 19 | 1 of 11 | 127 (0) | 165701 | 748 |
| cases-v9.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) |  | model | 79 of 100 | 9 of 65 | 2 of 35 | 22 of 24 | 19 of 19 | 11 of 11 | 127 (0) | 165701 | 748 |
| cases-v9.jsonl | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b (yes) |  | hybrid | 89 of 100 | 1 of 65 | 4 of 35 | 21 of 24 | 19 of 19 | 11 of 11 | 127 (0) | 165701 | 748 |

Hybrid result by kind of claim on the last run above (cases-v9.jsonl): where the remaining errors are.

| Kind of claim | Claims | Class agreed | Wrongly accepted |
|---|---:|---:|---:|
| supported_derived | 7 | 4 | 0 |
| ambiguity | 8 | 5 | 0 |
| partial_fulfilment | 3 | 2 | 0 |
| conditional_obligation | 6 | 4 | 0 |
| contradictory_passage | 4 | 3 | 1 |
| supported | 6 | 5 | 0 |
| quantity | 4 | 4 | 0 |
| causal_inference | 4 | 4 | 0 |
| negation | 5 | 5 | 0 |
| misquotation | 4 | 4 | 0 |
| multi_party | 5 | 5 | 0 |
| supported_paraphrase | 8 | 8 | 0 |
| supported_condition_kept | 5 | 5 | 0 |
| selective_quotation | 3 | 3 | 0 |
| obligation_not_performance | 5 | 5 | 0 |
| party_attribution | 6 | 6 | 0 |
| irrelevant | 4 | 4 | 0 |
| date | 4 | 4 | 0 |
| disputed | 5 | 5 | 0 |
| supported_negative | 4 | 4 | 0 |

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

### Retrieval with a hosted model (expansion and reranking)

From `benchmarks/retrieval/llm_assist.py`; recall@10 / MRR. The queries are headnote narratives of reported cases, which a large model may have seen. Not used by the product unless a gain holds on the frozen queries.

| Queries | Model | Task | pipeline | expand | rerank | both | Calls (failed) | Tokens |
|---|---|---|---|---|---|---|---:|---:|
| dev (63) | nemotron-3.5-lightning-30b-a3b | statutes | 0.643 / 0.34 | 0.624 / 0.368 | 0.508 / 0.309 | 0.537 / 0.274 | 264 (1) | 556692 |
| dev (30) | nemotron-3.5-lightning-30b-a3b | judgments | 0.46 / 0.3 | 0.452 / 0.286 | 0.367 / 0.159 | 0.37 / 0.193 | 264 (1) | 556692 |
| dev (63) | nemotron-3.5-super-vl-120b-a12b | statutes | 0.643 / 0.34 | 0.638 / 0.431 | 0.601 / 0.411 | 0.63 / 0.417 | 265 (0) | 549173 |
| dev (30) | nemotron-3.5-super-vl-120b-a12b | judgments | 0.46 / 0.3 | 0.594 / 0.306 | 0.533 / 0.24 | 0.561 / 0.258 | 265 (0) | 549173 |
| frozen (25) | nemotron-3.5-super-vl-120b-a12b | statutes | 0.56 / 0.237 | 0.62 / 0.3 | 0.54 / 0.377 | 0.7 / 0.501 | 147 (0) | 328497 |
| frozen (25) | nemotron-3.5-super-vl-120b-a12b | judgments | 0.449 / 0.313 | 0.569 / 0.495 | 0.489 / 0.298 | 0.569 / 0.362 | 147 (0) | 328497 |

## Pipeline mechanics (mock provider)

Provider: mock-extractive-v1 (deterministic; measures plumbing, not reasoning). 18 of 18 runs completed (5 synthetic scenarios × 3 modes). Model calls by mode: {'express': [5, 6], 'standard': [9, 10], 'comprehensive': [19, 24]}.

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

## Judge cases with a known answer (real models)

Synthetic cases written so the supported direction is known (benchmarks/judge_cases/). Scoring is at case level (see benchmarks/judge_eval.py). "Partly" means "both partly supported" where one side was stronger. "Wrong side" is a finding for the party the record does not support. "Incorrect (other)" is a finding for each side, one side only where both were supported, or any finding where the record supports none. Correct findings and justified abstentions are different things and are never added together. Every expected answer was written by the system's authors or by a model acting as a separate case writer; none by a lawyer.

### The model's own labels, the result as run, and the result under the abstention safeguard

No model was called to produce the third column: it applies one rule to the stored output (an abstention is never turned into a finding by the element table). **A difference between the columns is post-processing, not a change in the model.**

| Case | Expected | Model's own labels | As run | Under the safeguard |
|---|---|---|---|---|
| J1-a-clear | A | partly | correct | correct |
| J2-b-clear | B | unnecessary abstention | wrong side | unnecessary abstention |
| J6-a-clear | A | partly | incorrect (other) | incorrect (other) |
| J7-b-clear | B | partly | partly | partly |
| J8-both | both | correct | unnecessary abstention | unnecessary abstention |
| J9-insufficient | insufficient | justified abstention | justified abstention | justified abstention |
| J10-conflicting-documents | insufficient | incorrect (other) | justified abstention | justified abstention |
| J3-both | both | correct | unnecessary abstention | unnecessary abstention |
| J4-insufficient | insufficient | justified abstention | justified abstention | justified abstention |
| J5-conflicting-documents | insufficient | justified abstention | justified abstention | justified abstention |
| J11-b-clear | B | partly | unnecessary abstention | unnecessary abstention |
| J12-a-clear | A | partly | unnecessary abstention | unnecessary abstention |
| J13-both | both | correct | unnecessary abstention | unnecessary abstention |
| J14-conflicting-documents | insufficient | incorrect (other) | justified abstention | justified abstention |
| J15-a-clear | A | partly | unnecessary abstention | unnecessary abstention |
| J16-b-clear | B | partly | unnecessary abstention | unnecessary abstention |

| Column | correct | justified abstention | partly | unnecessary abstention | wrong side | incorrect (other) | run failed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Model's own labels | 3 | 3 | 7 | 1 | 0 | 2 | 0 |
| As run | 1 | 5 | 1 | 7 | 1 | 1 | 0 |
| Under the safeguard | 1 | 5 | 1 | 8 | 0 | 1 | 0 |

### Every configuration run so far

One run per case. Tokens and seconds are means per case. Cost is not shown: no price was verified.

| Config | Model | Fast model | Judge reasons | Mode | Commit | Cases | correct | justified abstention | partly | unnecessary abstention | wrong side | incorrect (other) | run failed | Schema repairs | Mean s | Mean tokens | Judgment citations (with paragraph / with page) |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| - | ngj-qwen3.5-4b-16k:latest | - | no | express | 900fd74 (earlier judge) | 5 | 1 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 1318 | 20637 | not recorded |
| - | ngj-qwen3.5-4b-16k:latest | - | no | express | 5fb97d3 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 825 | 25054 | not recorded |
| - | ngj-qwen3.5-4b-16k:latest | - | no | express | 3b1b459 | 4 | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 855 | 19373 | not recorded |
| qwen | ngj-qwen3.5-4b-16k:latest | - | no | express | eb13320 | 12 | 0 | 5 | 0 | 7 | 0 | 0 | 0 | 0 | 1197 | 22366 | not recorded |
| lightning | nemotron-3.5-lightning-30b-a3b | nemotron-3.5-lightning-30b-a3b | no | express | f0cfa14 | 16 | 1 | 5 | 0 | 10 | 0 | 0 | 0 | 0 | 53 | 19185 | not recorded |
| super | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | express | f0cfa14 | 16 | 4 | 5 | 0 | 6 | 0 | 1 | 0 | 1 | 88 | 26064 | not recorded |
| rag | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | baseline | f0cfa14 | 16 | 2 | 5 | 0 | 9 | 0 | 0 | 0 | 2 | 32 | 10748 | not recorded |
| hybrid | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | f0cfa14 | 16 | 1 | 5 | 1 | 9 | 0 | 0 | 0 | 1 | 86 | 26124 | not recorded |
| full | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | comprehensive | f0cfa14 | 16 | 4 | 5 | 0 | 7 | 0 | 0 | 0 | 2 | 290 | 116152 | not recorded |
| deep | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | yes | express | f0cfa14 | 16 | 5 | 5 | 1 | 4 | 0 | 1 | 0 | 34 | 340 | 64306 | not recorded |
| final-rules-only | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | bf7407b | 16 | 1 | 5 | 1 | 9 | 0 | 0 | 0 | 0 | 66 | 20608 | not recorded |
| final | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | bf7407b | 16 | 2 | 5 | 3 | 6 | 0 | 0 | 0 | 10 | 234 | 38899 | not recorded |
| s2-D-pilot | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | judge_first | e262efc | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 434 | 88665 | 0 (0 / 0) |
| s2-A | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | e262efc | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 3 | 134 | 39701 | 5 (4 / 1) |
| s2-D | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | judge_first | e262efc | 4 | 1 | 1 | 0 | 2 | 0 | 0 | 0 | 1 | 257 | 106870 | 2 (2 / 0) |
| s2-E | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | e262efc | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 84 | 33747 | 6 (3 / 3) |
| s2-E2 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | 1a45197 | 6 | 2 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 94 | 37496 | 7 (0 / 3) |
| s2-A-untouched | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | 1a45197 | 10 | 1 | 2 | 0 | 7 | 0 | 0 | 0 | 1 | 96 | 32154 | 14 (1 / 12) |
| s2-E2-untouched | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | 1a45197 | 10 | 1 | 2 | 0 | 7 | 0 | 0 | 0 | 1 | 127 | 42865 | 17 (5 / 10) |
| s2-D-pilot | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | judge_first | a4f605d | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 759 | 183395 | not recorded |
| s3-symbolic-dev | nemotron-3.5-super-vl-120b-a12b | - | no | symbolic | c747f9f | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 20 | 3990 | 0 (0 / 0) |
| s3-symbolic-dev2 | nemotron-3.5-super-vl-120b-a12b | - | no | symbolic | 5328072 | 6 | 0 | 1 | 0 | 5 | 0 | 0 | 0 | 0 | 17 | 4148 | 0 (0 / 0) |
| s3-symbolic-dev3 | nemotron-3.5-super-vl-120b-a12b | - | no | symbolic | ce899c4 | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 18 | 4120 | 0 (0 / 0) |
| s3-symbolic-dev4 | nemotron-3.5-super-vl-120b-a12b | - | no | symbolic | a898b83 | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 12 | 3973 | 0 (0 / 0) |
| s3-symbolic-dev5-judge-reasons | nemotron-3.5-super-vl-120b-a12b | - | yes | symbolic | 934e38d | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 1 | 177 | 15108 | 0 (0 / 0) |
| s3-symbolic-untouched | nemotron-3.5-super-vl-120b-a12b | - | no | symbolic | dd28e5b | 10 | 2 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 13 | 3882 | 0 (0 / 0) |
| s4-capacity | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | bf26153 | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 24 | 4795 | 0 (0 / 0) |
| s4-capacity-v3 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | bf26153 | 6 | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 5234 | 0 (0 / 0) |
| s4-dev-v3 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | bf26153 | 16 | 10 | 3 | 1 | 2 | 0 | 0 | 0 | 0 | 25 | 5654 | 0 (0 / 0) |
| s4-untouched-v3 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | d9fd910 | 14 | 10 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 29 | 6107 | 0 (0 / 0) |
| s4-untouched-advocacy | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | d9fd910 | 14 | 10 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 29 | 10691 | 0 (0 / 0) |
| s4-untouched-rag | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | baseline | 81d92b8 | 10 | 1 | 2 | 0 | 7 | 0 | 0 | 0 | 0 | 44 | 16958 | 0 (0 / 0) |
| s4-untouched-rag | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | baseline | ad3f9f2 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 42 | 19492 | 0 (0 / 0) |
| s4-capacity-v4 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | 08616c6 | 6 | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 23 | 5024 | 0 (0 / 0) |
| s4-untouched-express | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | ad3f9f2 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 162 | 37594 | 1 (0 / 1) |
| s4-w-v4 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | 08616c6 | 14 | 10 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 28 | 6126 | 0 (0 / 0) |
| s4-untouched-express | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-lightning-30b-a3b | no | express | 08616c6 | 5 | 1 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 222 | 45443 | 4 (4 / 0) |
| s4-untouched-v3-repeat2 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | 08616c6 | 4 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 27 | 6286 | 0 (0 / 0) |
| s5-adaptive-pilot | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | 7dee720 | 2 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 38 | 11096 | 0 (0 / 0) |
| s5-w13-v5 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | eb3dcf0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 35 | 7668 | 0 (0 / 0) |
| s6-stage1-v5 | nemotron-3.5-super-vl-120b-a12b | nemotron-3.5-super-vl-120b-a12b | no | symbolic | 9e2e938 | 10 | 5 | 2 | 1 | 2 | 0 | 0 | 0 | 0 | 40 | 6859 | 0 (0 / 0) |

Rows at different commits are different code and are not a like-for-like comparison. A handful of cases per row is not a study.

## Symbolic mode (experimental): rule evaluation and judge review

From `benchmarks/symbolic_score.py`. The rule templates are provisional and unreviewed (LEGAL_RULES.md). "Rules alone" is what the rule evaluation would give from the checked readings; the mode itself outputs the right-hand column, in which nothing is decided unless the independent judge reaches the same conclusion. Expected answers were written by a model acting as a separate case writer, not by a lawyer.

### untouched set (U1-U10), commit dd28e5b, judge not reasoning, run once

Mean tokens a case: 3882. The judge's own conclusions: {'both_partially_supported': 7, 'insufficient_evidence': 3}.

| Case | Expected | Rule | Rules alone | After judge review |
|---|---|---|---|---|
| U1-a | A | IN-CIV-SUPPLY-001 | correct | unnecessary abstention |
| U10-b | B | IN-CIV-DEBT-001 | unnecessary abstention | unnecessary abstention |
| U2-b | B | IN-CIV-REFUND-001 | correct | unnecessary abstention |
| U3-both | both | IN-CIV-SUPPLY-001 | correct | correct |
| U4-insufficient | insufficient | IN-CIV-CONTRACT-000 | justified abstention | justified abstention |
| U5-a | A | IN-CIV-REFUND-001 | correct | unnecessary abstention |
| U6-b | B | IN-CIV-DEBT-001 | wrong side | unnecessary abstention |
| U7-both | both | IN-CIV-DEBT-001 | correct | correct |
| U8-conflict | insufficient | IN-CIV-SUPPLY-001 | justified abstention | justified abstention |
| U9-a | A | IN-CIV-DEBT-001 | correct | unnecessary abstention |

| | correct | justified abstention | partly | unnecessary abstention | wrong side | incorrect (other) | run failed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rules alone | 6 | 2 | 0 | 1 | 1 | 0 | 0 |
| After judge review | 2 | 2 | 0 | 6 | 0 | 0 | 0 |

## Rule library v3 on Nemotron Super (ninth round)

**Read with the tenth-round section below: a later run of one of these cases found for the wrong side.** Rows of `benchmarks/results/judge_eval.jsonl` whose `config` starts with `s4-`. The rule templates are provisional and not reviewed by a lawyer; expected answers are the case writers', not a lawyer's. W1-W14 had never been run before this round and were run once with the code frozen. Library v4 and the rule on disputed who-is-bound documents were written after those results had been read; they have their own rows and are regression checks, not independent results. An arm stopped at its token cap covers fewer cases, and is compared only on the cases it ran.

| Arm | Cases | correct | justified abstention | partly | unnecessary abstention | wrong side | incorrect (other) | run failed | Mean tokens | Mean seconds | Status of the cases |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Six capacity cases, rule library v2 (before the fix) | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 4795 | 24 | development |
| Six capacity cases, rule library v3 | 6 | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 5234 | 24 | development: the fix was made on these |
| Sixteen earlier cases (D1-D6, U1-U10), library v3 | 16 | 10 | 3 | 1 | 2 | 0 | 0 | 0 | 5654 | 25 | development: read in earlier rounds |
| D. Symbolic with ElementReviewJudge, fourteen untouched cases (W1-W14), run once | 14 | 10 | 2 | 1 | 1 | 0 | 0 | 0 | 6107 | 29 | untouched |
| E. Symbolic with dual advocacy on the table, same fourteen | 14 | 10 | 2 | 2 | 0 | 0 | 0 | 0 | 10691 | 29 | untouched; the arm was written before these results were read |
| A. Single model with retrieval (baseline mode), same cases | 12 | 2 | 2 | 0 | 8 | 0 | 0 | 0 | 17380 | 44 | untouched |
| B. Stable Express, same cases | 6 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 44135 | 212 | untouched |
| D repeated on four of the cases, library pinned to v3 | 4 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 6286 | 27 | variance |
| Six capacity cases, rule library v4 | 6 | 5 | 1 | 0 | 0 | 0 | 0 | 0 | 5024 | 23 | development |
| Library v4 on the fourteen W cases | 14 | 10 | 2 | 1 | 1 | 0 | 0 | 0 | 6126 | 28 | regression check: these cases had been read when v4 was written |

### Case by case (untouched)

| Case | Expected | A single model | B Express | D symbolic | E with advocacy |
|---|---|---|---|---|---|
| W1-a | A | correct | unnecessary abstention | correct | correct |
| W2-b | B | unnecessary abstention | unnecessary abstention | correct | correct |
| W3-both | both | unnecessary abstention | unnecessary abstention | correct | correct |
| W4-insufficient | insufficient | justified abstention | justified abstention | justified abstention | justified abstention |
| W5-a | A | unnecessary abstention | correct | correct | correct |
| W6-b | B | unnecessary abstention | unnecessary abstention | correct | partly |
| W7-both | both | unnecessary abstention | not run | correct | correct |
| W8-conflict | insufficient | justified abstention | not run | justified abstention | justified abstention |
| W9-a | A | unnecessary abstention | not run | partly | partly |
| W10-b | B | unnecessary abstention | not run | correct | correct |
| W11-a | A | correct | not run | correct | correct |
| W12-b | B | unnecessary abstention | not run | correct | correct |
| W13-b | B | not run | not run | unnecessary abstention | correct |
| W14-a | A | not run | not run | correct | correct |

On the 6 cases every arm ran: A single model 2 right; B Express 2 right; D symbolic 6 right; E with advocacy 5 right. "Right" is correct or a justified abstention.

Run-to-run variance: 4 of the untouched cases were run 2 times in arm D; 4 gave the same result every time. Differing: none.

### Counterfactual checks (symbolic mode, hosted)

From `benchmarks/counterfactual.py`: one thing is changed in a case and the result must move the way it has to, whatever the right answer is. The relationships are the authors'.

| Change | Variants | Relationship held |
|---|---:|---:|
| dispute_document | 5 | 5 |
| drop_document | 5 | 5 |
| other_state | 2 | 2 |

These checks ran on library v4. One variant showed a flaw the relationships do not test: with the deed of guarantee marked disputed, the result went to the respondent, although a disputed guarantee is not shown not to exist. The evaluation now takes no view when a who-is-bound condition rests on a disputed document; recomputing the 94 stored evaluations of this round changes only that variant.

Failures: none.

### Rule-driven retrieval (no model): not adopted

`benchmarks/retrieval/rule_driven.py` on the dev queries: the dispute is matched to a rule template and the template's conditions are added to the query. 47 of 79 queries matched a specific template by keyword, far more than can be money claims of those kinds: the queries are Supreme Court headnotes across all of civil and public law and the library covers eight kinds of claim. Recall@10 on the matched queries: statutes 0.645 with the pipeline, 0.447 with rule terms; judgments 0.415 and 0.372. It was worse, so it was not run on the frozen queries and is not used. In symbolic mode the statutes shown are the ones the template cites, which needs no search.

### Corpus coverage of the provisions the templates cite

`scripts/gen_rule_authorities.py` searched the 619 judgments held for each section a template cites. Sections named by at least one judgment: contract-act-1872:73 (10), contract-act-1872:74 (7), contract-act-1872:55 (4). Sections no judgment in the corpus names: contract-act-1872:126, contract-act-1872:128, contract-act-1872:182, contract-act-1872:186, contract-act-1872:188, contract-act-1872:226, contract-act-1872:230, contract-act-1872:233, contract-act-1872:235, contract-act-1872:237, contract-act-1872:37, sale-of-goods-act-1930:57, sale-of-goods-act-1930:59, consumer-protection-act-2019:2, consumer-protection-act-2019:35, consumer-protection-act-2019:39, consumer-protection-act-2019:69, tn-tenancy-act-2017:11. This is a coverage gap in the corpus, not a ranking failure: no search can return what is not held. The candidates found are listed, as provisional and unreviewed, in LEGAL_REVIEW_PACKAGE.md and `legal_data/rules/authorities-v1.json`.

## Adaptive advocacy, annotator agreement and retrieval failures (tenth round)

### Live pilot of adaptive advocacy: two cases, and the first wrong-side result

Only the tokens left of the authorised budget were used, so this is two cases and proves nothing about benefit. It did find a fault. Case W13 (an advance paid to a former salesman after written notice that he had no authority) had given an unnecessary abstention three times and a correct result once with always-on advocacy. On this run one reading took the salesman's receipt as showing authority (P3) while the notice (N2) was also established, and rule library v4 then found for the claimant: **a wrong-side result, produced by the rule evaluation before any advocate spoke** (neither advocate raised a challenge). Library v5 makes an established answer defeat the condition it answers. One further run of the case on v5 abstained. The earlier statement that symbolic mode produced no wrong-side finding held for 80 runs and no longer holds: it is 1 in 83, and the same case has now given three different results in six runs.

| Run | Case | Result | Tokens | Seconds |
|---|---|---|---:|---:|
| s5-adaptive-pilot | W13-b | wrong side | 12393 | 51 |
| s5-adaptive-pilot | W6-b | correct | 9799 | 26 |
| s5-w13-v5 | W13-b | unnecessary abstention | 7668 | 35 |

### The controller applied to stored runs (no model)

`benchmarks/adaptive_offline.py` on the stored tables of the fourteen W cases: the controller would open argument on 9 of 14 cases and on 16% of all conditions (always-on advocacy opens every condition of every case). Always-on advocacy changed the result on W6-b, W13-b; the controller would have opened W13-b of those. This measures selectivity only. What adaptive advocacy would decide needs a model, and the W cases had been read when the triggers were written. The three-arm comparison (independent review, always-on, adaptive) on cases not yet run is in docs/INFERENCE_BUDGET.md and has not been run.

### Evidence sets: a second annotator

`benchmarks/support/agreement.py`. The second annotator was a language model shown only claims and documents. Neither annotator is a lawyer. The stored verifier answers are rescored; no model was called. The eighth set was scored with the verifier before this round's changes and the ninth after, so the two rows do not compare verifiers: that needs both verifiers on the same frozen set (docs/INFERENCE_BUDGET.md).

| Set | Labels agree | Cohen's kappa | Accept or not agree | Hybrid vs first labels | vs second labels | Where both agree | Unsupported accepted (both agree) | Supported not passed (both agree) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cases-v8.jsonl | 93 of 100 | 0.91 | 100 of 100 | 77 of 100 | 82 of 100 | 77 of 93 | 0 of 58 | 4 of 35 |
| cases-v9.jsonl | 96 of 100 | 0.949 | 100 of 100 | 89 of 100 | 91 of 100 | 88 of 96 | 1 of 61 | 4 of 35 |

All disagreements between the annotators are among classes that are not accepted (partly supported, contradicted, ambiguous, insufficient); they never disagree on whether a claim is supported.

### Retrieval failure analysis (no model)

`benchmarks/retrieval/failure_analysis.py`. Every relevant label is put in one class. No label is missing from the corpus or excluded by date: the labels are built from the corpus, so these sets cannot show a coverage failure (docs/PRECEDENT_COVERAGE.md shows it another way). The misses divide between ranking and vocabulary. Multi-query retrieval (the query in three parts, fused by reciprocal rank) was tried on the development queries and then confirmed once on the frozen ones.

| Set | Task | Found in first 10 | Ranked 11 to 50 | No shared terms | Other | Recall@10 pipeline | Recall@10 multi-query |
|---|---|---:|---:|---:|---:|---:|---:|
| dev | statutes | 50 | 16 | 17 | 0 | 0.627 | 0.496 |
| dev | judgments | 21 | 10 | 11 | 0 | 0.46 | 0.512 |
| frozen | statutes | 13 | 7 | 8 | 0 | 0.48 | 0.52 |
| frozen | judgments | 20 | 12 | 11 | 0 | 0.449 | 0.492 |

Judgments gain about 0.04 to 0.05 on both sets; statutes lose on one and gain on the other. Multi-query retrieval is therefore not adopted for statutes, and for judgments it is a small confirmed gain that is not yet switched on (production defaults are unchanged). The targets of 0.95 and 0.90 are far off: about a third of the relevant items share no distinctive word with the facts, which no reordering can fix. No fresh query set could be built, because every qualifying report in the corpus is already in the development or frozen set. Legal applicability of what is retrieved is not measured by these labels.

## Stage 1: rule library v5 on validation cases never run before (eleventh round)

Twelve validation cases were designated and the rule library frozen by hash (b0f51879b7455523) in a commit made before any run. Symbolic mode, no advocacy, nvidia/nemotron-3.5-super-vl-120b-a12b, library pinned to version 5, code at commit 9e2e938. The approved budget was 75,000 tokens; a case was started only while a further case could not exceed it. **10 cases ran on 68,591 tokens; F20-a, F23-b did not run.** Expected answers are a case writer's, unreviewed.

| Case | Expected | Result | Tokens | Seconds | Model calls |
|---|---|---|---:|---:|---:|
| F01-a | A | correct | 5809 | 28 | 2 |
| F02-b | B | correct | 7551 | 42 | 3 |
| F03-both | both | unnecessary abstention | 8757 | 67 | 3 |
| F04-insufficient | insufficient | justified abstention | 6598 | 31 | 3 |
| F07-a | A | correct | 5676 | 30 | 2 |
| F08-b | B | correct | 8065 | 43 | 3 |
| F13-both | both | correct | 8225 | 32 | 3 |
| F14-a | A | unnecessary abstention | 5697 | 37 | 2 |
| F15-insufficient | insufficient | justified abstention | 4829 | 29 | 2 |
| F16-b | B | partly | 7384 | 66 | 3 |

| | correct | justified abstention | partly | unnecessary abstention | wrong side | incorrect (other) | run failed |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 cases | 5 | 2 | 1 | 2 | 0 | 0 | 0 |

**Acceptance: not met.** 7 of 10 were correct or justified abstentions (5 correct decisive findings, 2 justified abstentions); the bar was 11 of 12, and with 2 cases not run the most this run could have reached is 9. Wrong-side findings: 0. Decisive findings with an established condition that has no passage located in the record: 0. With ten cases, zero wrong-side findings is weak evidence: it is compatible with a true rate of anything up to about one in four (95% bound).

What went wrong in the three cases that were not right (stored tables, read after the run; no rule was changed):

- F14-a (consumer defect, expected A): every condition of the claim was established, and no view was taken because no document linked "Party B" to the shop named on the invoice. Nobody disputed who sold the phone. The who-is-bound rule blocks a result even where capacity is not in issue. Same cause as the consumer demonstration of the ninth round.
- F03-both (two consignments, expected both): the dispute was matched to the general contract template, one passage the reader gave was not in the document it named, so that condition became unknown, and a part-performed condition was read as not established.
- F16-b (deposit set off, expected B): the deductions (Rs 62,000) exceed the deposit (Rs 60,000), but the reader marked the respondent's answer as covering part of the sum, so the table gave "both partly supported". An arithmetic misreading of extent.

## Not measured

Citation applicability, statutory interpretation, precedent applicability, the quality of advocacy and rebuttal (countable debate outcomes are recorded, nobody graded an argument), contradiction detection on real case material, fairness across cases, run-to-run variance beyond the repeats reported above, historical replay with a hosted model, standard mode on a hosted model, and cost. See EVALUATION_METHODOLOGY.md.

---

## 5.0 deterministic addendum (31 December 2026; hand-maintained, not a hosted benchmark)

The generated sections above are unchanged. This addendum records **deterministic** verification of the root-cause fixes; no hosted model was called, the 24 frozen test cases were not run, and no expected label was altered.

**Automated checks on the final tree:** `pytest -q` → **638 passed** (574 at the `e61da4a` baseline + 64 new tests); Playwright → **40 passed** (3.9 min, mock provider, isolated port); `ruff check .` clean; `pnpm build` clean.

**Four priority cases replayed with scripted readings that reproduce the recorded faults** (`tests/unit/test_deterministic_layer.py`):

| Case | Scripted fault | Deterministic outcome | Expected |
|---|---|---|---|
| W13-b | P3 authority from the salesman's own receipt; E1 via that receipt | AUTH-06 (s.208 notice): P3 downgraded, payment element non-binding; `b_better_supported` | B |
| F14-a | all capacity conditions unresolved though identity was never disputed | identity admission P4/P5 fills capacity; `a_better_supported` | A |
| F03-both | rejection passage cited against the purchase order | reference recovered `#1 → #3` (unique match, logged); D3 part; `both_partially_supported`; ledger Rs 2,00,000 due | both |
| F16-b | set-off established but labelled `part` | Rs 62,000 vs Rs 60,000 → extent corrected to `whole`; refund 0; excess Rs 2,000 not awarded; `b_better_supported` | B |

**Other deterministic evidence:** identity resolver tests over the six capacity packets (employee/director → N1, guarantee → P2, notice → N2, principal letter → P3, ambiguous → abstain); authority decision-table tests including every cited section's presence in the corpus; reference resolver recovery/ambiguity tests; remedy ledger 14 tests including 400 seeded random invariants and boundary values (0, one rupee under/over, exact, excess).

**What this does not show:** that a real model now reads these cases correctly, that v6 rules are legally correct (all remain unreviewed machine drafts), or any improvement in hosted accuracy, recall or token use. The scripted readings are deliberately the faulty ones; the tests prove the deterministic guard rails and arithmetic, not model performance. Old and new evidence verifiers were not compared on identical frozen sets (that comparison still needs hosted tokens).
