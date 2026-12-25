# Hackathon readiness

Scored by the authors against the brief's own rubric, with the evidence for each score. **This is not 10/10 and is not claimed to be.** No lawyer and no independent reviewer has assessed the system.

## Score: 67 / 100

| Category | Weight | Score | Evidence | What holds it back |
|---|---:|---:|---|---|
| Indian constitutional and statutory intelligence | 12 | 7 | 20 Acts / 1,817 sections from India Code with checksums; live re-check 60/60 identical; 13 Articles from the official PDF; commencement never guessed; temporal engine with 261 scenarios | No per-section amendment history, no State law, no Schedules or Rules, only 13 Articles, no reasoning about when constitutional provisions apply |
| Historical precedent intelligence | 13 | 5 | 20 Supreme Court reports with page pinpoints and PDF hashes; citation graph (226 mentions); bench-strength and Article 141 rules; temporal retrieval | 20 cases against a target of 500; no ratio extraction; no treatment (overruling) data; no High Courts or commissions; paragraph-level citation absent |
| Dual-agent adversarial innovation | 15 | 10 | Separate prompts and retrieval; full real-model proceeding with 9 challenges and 9 rebuttals; existence, support and date checks on every argument; adverse-authority field; explicit concessions supported | On the small local model only 6 of 30 arguments cited evidence and none was conceded; ablation (one run per arm) shows no measurable difference from a single model; no lawyer graded the arguments |
| Evidence grounding and verification | 10 | 8 | Hashing, type sniffing, ClamAV, OCR, custody trail; support checks 30/32 on a labelled set; disclosure control | Lexical support checks only; no automatic contradiction detection between documents; no encryption at rest |
| Agentic orchestration | 10 | 8 | Durable stage runner with pause, resume, cancel, crash recovery, budgets; survived a 107-minute real run; three modes | Not LangGraph (a deliberate choice, documented); in-process background execution; no multi-worker locking |
| Advanced innovation modules | 10 | 7 | ReverseTrial, what-if, stress test with re-opening, label-swap test, reconsideration, timeline, precedent comparison, replay with leakage check | Replay has 2 packets, not 50; Precedent Battle is an API and screen, not part of the debate |
| Fairness, safety and abstention | 8 | 6 | Name masking, equal turns, label-swap test, judge guards, civil-only scope guard (57-item set), abstention shown on real runs | Scope rules are keyword-based; no fairness study across cases; free-text identity mentions not masked |
| Security and privacy | 8 | 6 | Attack suite (15 tests) plus access-control, upload, injection tests; scanners run; no agent sees confidential material | Self-assessed only; per-process rate limiter and audit lock; no backups; no compliance assessment |
| UI/UX and accessibility | 5 | 4 | Nine screens to a pinned design; screenshots; 22 browser tests incl. phone layouts and keyboard skip link | No screen-reader testing; live/failed views have no UI test |
| Testing and reproducibility | 5 | 4 | See the counts in BENCHMARK_REPORT.md; CI on SQLite, PostgreSQL and browser; clean-clone check; frozen datasets | No real-model evaluation set; benchmark sets written by the authors |
| Deployment and documentation | 4 | 2 | Local run verified from a clean clone; documentation set; Docker files linted | Docker and Compose never built or run; nothing deployed |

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

1. A capable hosted model, then a graded evaluation by an Indian lawyer on 20–30 cases (the dual-agent and fairness scores rest on this).
2. Corpus growth through the same pipeline: more Supreme Court reports are a manifest edit away; High Courts need a new source.
3. A lawyer-reviewed treatments file so overruled cases can be marked.
4. Running the Docker stack once.

Qualified Indian legal professional review remains necessary before any consequential real-world use.
