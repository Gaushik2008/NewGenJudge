# Hackathon readiness

Scored by the authors against the brief's own rubric, with the evidence for each score. **This is not 10/10 and is not claimed to be.** No lawyer and no independent reviewer has assessed the system.

## Score: 70 / 100

Recalculated on 25 December 2026 against the same rubric and weights. The previous figure was 67. Three rows went up on measured evidence, two went down because a stricter measurement replaced a kinder one.

| Category | Weight | Score | Was | Evidence | What holds it back |
|---|---:|---:|---:|---|---|
| Indian constitutional and statutory intelligence | 12 | 8 | 7 | 22 Acts and 13 Articles with checksums; 919 amendment events; retrieval by legal issue, section number and courts' own citations; held-out statute recall@10 0.48 against 0.22 for plain BM25 | Half the labelled provisions are still outside the first ten; no earlier wording of any amended section; 499 of 702 headnote-named provisions are in Acts not in the corpus; Tamil Nadu tenancy Act is a PRS-prepared copy |
| Historical precedent intelligence | 13 | 8 | 5 | 619 judgments pinned by citation and PDF hash; 13,597 printed paragraphs; 1,581 reporter holdings; citation graph used in retrieval; a cited paragraph that reports counsel's submission is flagged | Nothing officially verified; holdings are the reporter's words and unreviewed; treatment known for 14 judgments; held-out judgment recall@10 0.45; no consumer commissions |
| Dual-agent adversarial innovation | 15 | 9 | 10 | Separate advocates, challenges tied to a named argument, rebuttals tied to the challenge, repetition dropped, per-issue evidence matrix before argument | On the local model the standard mode used 51.6k tokens against 26.3k for express and produced the same single finding that takes a side; no concession in any run; no lawyer graded an argument |
| Evidence grounding and verification | 10 | 7 | 8 | Hashing, sniffing, OCR, custody; six support classes; dates, rupee amounts, counted quantities and quotations checked by rule; 0 false acceptances on 101 development claims | On 52 unseen claims 5 of 35 unsupported ones were accepted and class accuracy was 79%; wrong attribution between parties is not detected |
| Agentic orchestration | 10 | 8 | 8 | Durable stage runner with pause, resume, cancel, budgets; restart recovery now passes in CI on the Docker stack | In-process execution; a reboot lost one case mid-run and it had to be restarted from the beginning |
| Advanced innovation modules | 10 | 7 | 7 | ReverseTrial, what-if, stress test, label swap, reconsideration, timeline, replay with leakage check and six mandatory reviewer checks | Two replays run on a real model and both took no side on every issue the court decided; 229 candidates unreviewed |
| Fairness, safety and abstention | 8 | 6 | 6 | Both no-evidence and conflicting-document cases abstained correctly; unnecessary abstention and unsupported decisiveness are scored separately | Of the three cases with a supported answer the old judge got one; rerun with the element-table judge is reported in BENCHMARK_REPORT.md when complete; five cases is not a study |
| Security and privacy | 8 | 6 | 6 | Attack suite; third scanner pass with no new finding | Self-assessed only |
| UI/UX and accessibility | 5 | 4 | 4 | Unchanged; 36 browser tests pass in CI | No screen-reader testing |
| Testing and reproducibility | 5 | 4 | 4 | 499 tests; frozen retrieval and support sets kept apart from development sets; every real-model row tied to a commit and model build | Labels are the authors' own or proxies; no independent annotator |
| Deployment and documentation | 4 | 3 | 2 | Images built and the stack (PostgreSQL, API, worker, web) run and restarted in CI | Nothing deployed anywhere |

## Critical blockers named in the brief

| Blocker | Present? | Basis |
|---|---|---|
| Fabricated legal citations | No | Structural reference checks; 0 of 1,158 fabricated statute citations accepted; attack tests in every mode |
| Fabricated historical judgments | No | Every judgment pinned to official e-SCR metadata and a PDF hash |
| Unauthorized cross-user access | None found | Access-control and attack tests |
| Broken primary workflows | None known | 22 browser tests |
| Criminal case assessment | No | Scope guard; 30 of 30 criminal or mixed descriptions blocked on the labelled set |
| Misrepresentation as an official court | No, with one lapse fixed | A real model wrote "the court should…" in a recommendation; such wording is now flagged |
| Unsupported binding conclusions | No | Everything is labelled non-binding; findings need cited evidence |
| Unverified benchmark claims | No | Every number is produced by a script in the repository |
| Missing evidence traceability | No | Arguments carry evidence ids and a support record |
| Non-functional dual-agent debate | No | Demonstrated on a real model |
| Fake historical replay | No | Real reports, hand-written packets with page references |
| Unresolved critical security vulnerabilities | None known | Self-assessed |

No blocker is present, but the absence of blockers is not readiness for real use.

## What would move the score most

1. A capable hosted model, then a graded evaluation by an Indian lawyer on 20–30 cases (the dual-agent and fairness scores rest on this). No hosted credentials were configured for this project, so none was benchmarked and no charge was incurred.
2. Corpus growth through the same pipeline: more Supreme Court reports are a manifest edit away; High Courts need a new source.
3. A lawyer-reviewed treatments file so overruled cases can be marked.
4. Running the Docker stack once.

Qualified Indian legal professional review remains necessary before any consequential real-world use.
