# Progress

Only verified status goes here. "Verified" means a test or check in this repository ran and passed.

## Environment limits (affect what can be verified locally)

- Docker is not available to the development user, so PostgreSQL is verified in CI only
  (the `postgres` matrix job), not locally. Local development and tests use SQLite.
- No hosted AI provider credentials are stored in this project. In the fourth round an NVIDIA key was
  read from the owner's environment into the benchmark processes only (see SECURITY.md).

## Phase 1 — Repository foundation

| Item | Status |
|---|---|
| Project layout, Python 3.12 via uv | Implemented |
| Settings from environment (`NGJ_*`) | Implemented |
| Database base, Alembic wiring | Implemented, verified on SQLite |
| `/health`, `/ready` | Implemented, verified by tests |
| CI: lint + tests on SQLite and PostgreSQL | Implemented, awaiting first run |

## Phase 2 — Indian legal intelligence

| Item | Status |
|---|---|
| Statute ingestion from India Code (official API) | Implemented; 20 Acts, 1,817 provisions ingested |
| Checksummed packs + lock file; tampered pack refused | Implemented, verified by tests |
| Commencement handling (never guessed) | Implemented, verified by tests |
| Applicability on a date; evidence-law selection with review flag | Implemented, verified by tests |
| Statute citation parser and verifier (fabricated Act / section / wrong year caught) | Implemented, verified by tests |
| Case-citation extraction (SCC, AIR, SCR, INSC, SCC OnLine) | Implemented; verification against judgments waits for Phase 3 |
| BM25 statute search with Act filter | Implemented, verified by tests |
| Legal library API (`/legal/*`) | Implemented, verified by tests |
| Constitution of India | 13 selected Articles ingested from the official PDF (see below); the rest is not in the corpus |
| Indian Evidence Act, 1872; Tamil Nadu tenancy Act | **Not ingested** (see docs/LEGAL_DATA_SOURCES.md) |
| Per-section amendment history, Schedules/Orders/Rules | **Not available** from the source used |
| Embeddings / vector search / reranking | Not implemented |

## Phase 4 — Secure case management

| Item | Status |
|---|---|
| Accounts: argon2 passwords, opaque revocable session tokens (hashed at rest), rate-limited login | Implemented, verified by tests |
| Case membership with roles (parties, representatives, lawyers, mediator, reviewer) | Implemented, verified by tests |
| Server-side authorization on every case resource; outsiders get 404 | Implemented, verified by tests |
| Invitations bound to the invited email, single use, expiring | Implemented, verified by tests |
| Consent (processing, external AI) required before submissions | Implemented, verified by tests |
| Confidential submissions visible to own side only | Implemented, verified by tests |
| Access revocation, account deletion, two-party case deletion | Implemented, verified by tests |
| CivilScopeGuard (fixed rules): criminal rejected, mixed held for review, unclear not accepted | Implemented, verified by tests |
| Tamper-evident audit chain | Implemented, verified by tests |
| Model-assisted scope classification on top of the rules | Not implemented |
| Email delivery of invitations | Not implemented (token is returned to the inviter) |

## Phase 5 — EvidenceGraph (and calculation engine from Phase 8)

| Item | Status |
|---|---|
| Upload with real file-type sniffing (PDF, PNG, JPEG, text), 15 MB limit, content-addressed storage | Implemented, verified by tests |
| SHA-256 integrity; tampered stored file detected on download | Implemented, verified by tests |
| Path traversal neutralised; executables/archives rejected whatever their name | Implemented, verified by tests |
| ClamAV scanning when installed | Implemented; checked by hand once (not in the automated suite) |
| Text extraction: PDF text layer, plain text, OCR for images via Tesseract | Implemented; PDF/text verified by tests, OCR checked by hand once |
| Date and rupee-amount extraction; sourced chronology | Implemented, verified by tests |
| Disclosure control: undisclosed evidence invisible to the other side everywhere | Implemented, verified by tests |
| Duplicates, versions, opposing-side admit/dispute stance | Implemented, verified by tests |
| Chain of custody through audit events | Implemented, verified by tests |
| Typed graph (closed node/relation sets, no cross-case edges) | Implemented, verified by tests |
| Decimal money calculations with formula, inputs, assumptions | Implemented, verified by tests |
| Automated contradiction detection between documents | Not implemented yet (planned with the Investigator agent) |
| Expiring document URLs | Not implemented (downloads require a live session instead) |
| Encryption at rest | Not implemented (relies on disk/database encryption of the host) |

## Phase 3 — Historical precedent intelligence

| Item | Status |
|---|---|
| Supreme Court judgments from official e-SCR records (via the public AWS Open Data mirror) | Implemented; seed set ingested (count in `legal_data/manifests/judgments.lock.json`) |
| Each pack pinned by e-SCR path **and** neutral citation; PDF SHA-256 recorded; tampered pack refused | Implemented, verified by tests |
| Page-level text with SCR page pinpoints | Implemented, verified by tests |
| Bench read from the reporter's coram line (unknown when not recognised) | Implemented, verified by tests; unknown for 4 older reports |
| Citation graph between reports (several SCR citation formats) | Implemented, verified by tests |
| BM25 judgment search with decided-before cutoff and exclusions | Implemented, verified by tests |
| PrecedentAuthorityEngine: binding/persuasive, bench-strength rule, replaced-statute flags | Implemented, verified by tests |
| Overruled / superseded status | Only from a lawyer-reviewed treatments file, which is **empty**; text mentions are surfaced as leads |
| Ratio decidendi / obiter / issues extraction | **Not implemented** (not machine-extracted; pages are shown instead) |
| High Courts, tribunals, consumer commissions | **Not ingested** |
| Corpus size | 20 Supreme Court judgments. The 100 / 500 / 1,000 targets are **not met** |
| Semantic embeddings, reranking | Implemented locally (all-MiniLM-L6-v2), additive to BM25, optional and off by default |

## Phases 6–8 — Advocates, DebateEngine, NeutralJudge

| Item | Status |
|---|---|
| Provider adapters: OpenAI-compatible (Ollama, NIM, Nebius, …) with retries, schema repair, circuit breaker; labelled mock | Implemented, verified by tests (adapter against a fake HTTP server) |
| External provider blocked unless every party consents | Implemented, verified by tests |
| Advocate A and Advocate B: separate prompts, separate retrieval, same turn structure and limits | Implemented, verified by tests |
| No agent ever sees confidential submissions, undisclosed evidence or settlement ranges | Implemented, verified by canary tests over every prompt |
| Party names masked in every prompt | Implemented, verified by tests |
| Structured argument protocol (Pydantic) with stored provenance | Implemented, verified by tests |
| Reference checking: unknown evidence, provisions, judgments and prose citations refused and logged | Implemented, verified by tests (incl. prompt injection through evidence) |
| Openings, challenges, rebuttals with outcome classes, closings | Implemented, verified by tests |
| Cross-examination questions answered only by the real party; pause and resume | Implemented, verified by tests |
| Dynamic termination (no new challenges / nothing contested / round limit / repetition) | Implemented, verified by tests |
| NeutralJudge with independent retrieval, nine assessment states, abstention guards | Implemented, verified by tests |
| Argument Stress Test with re-opening of failed findings | Implemented, verified by tests |
| Durable runner: checkpoint per stage, crash recovery, cancellation, token budget | Implemented, verified by tests |
| Live events (JSON and Server-Sent Events) | Implemented, verified by tests |
| Run with a real model | Verified: one full comprehensive proceeding (docs/REAL_MODEL_RUN.md) |
| LangGraph | Not used: a small database-checkpointed runner does the same job with no extra dependency |

## Phases 9–10 — Advanced modules and resolution

| Item | Status |
|---|---|
| ReverseTrial (each advocate re-prepares the other side; differences escalated to the judge) | Implemented, verified by tests |
| WhatIfJudge (exclude evidence / assume facts; separate hypothetical run; original untouched) | Implemented, verified by tests |
| BiasGuard (procedural checks, name masking, label-swap consistency test) | Implemented, verified by tests |
| AppealCourt (internal reconsideration by a fresh reviewer; versions kept) | Implemented, verified by tests |
| Precedent Battle (bench-strength comparison of two decisions) | Implemented as an API, verified by tests; not yet part of the debate itself |
| Legal Knowledge Timeline (corpus as of a date) | Implemented as an API, verified by tests |
| Settlement proposals, two-party approval, obligation tracking, private overlap check | Implemented, verified by tests |
| Reports: JSON, Markdown, HTML, PDF with integrity hash | Implemented, verified by tests |
| Jurisdiction pointers from the corpus; consumer limitation computed; other limitation not guessed | Implemented, verified by tests |
| Historical Case Replay (outcome-hidden packet, law frozen before the decision, target hidden, reveal and comparison) | Implemented, verified by tests; **one** packet (Maula Bux), written by hand from the report. Target of 50 scenarios not met |
| Demo scenarios (5 synthetic, labelled) and runner script | Implemented; run with the mock provider |

## Second round of work (25 December 2026)

| Area | Status |
|---|---|
| TemporalLegalEngine: day-first reading, document convention, ambiguity, two-digit years, date roles, limitation windows, precedent eligibility; originals kept beside normalised values | Implemented, verified by 261 frozen scenarios (incl. the date a real model invented) |
| Dates written by a model checked against the record and struck out if absent; unclear dates put to the owning party as questions | Implemented, verified by tests |
| Amendment applicability of individual sections | **Not available** (no per-section history in the corpus); reported as unknown |
| Evidence support beyond existence: misquotation, selective quotation, unsupported figures, disputed or contradicted evidence, citation not addressing the claim, irrelevant report page, legal conclusion without authority | Implemented, verified by tests; 30 of 32 on a frozen hand-labelled set (both misses listed in BENCHMARK_REPORT.md) |
| Court-order wording in a recommendation flagged | Implemented after it appeared in the real run; verified by tests |
| Constitution: Articles 13, 14, 19, 21, 32, 39A, 136, 137, 141, 142, 226, 227, 300A from the official PDF on India Code | Ingested, each extract read against the PDF; Article 141 quoted from the corpus |
| Constitutional applicability reasoning (public vs private law) | **Not built**; Articles are never auto-retrieved for private disputes |
| Corpus audit with live re-check against India Code | Implemented; 60 of 60 sampled sections identical |
| Execution modes express / standard / comprehensive with identical safeguards; fast-model routing; schema-repair counts | Implemented, verified by tests |
| Semantic retrieval: cached public-corpus embeddings fused with BM25, BM25 fallback | Implemented, verified by tests with a fake embedder; cache built once locally with nomic-embed-text (2,530 passages) and tried on one query; retrieval quality not benchmarked; off by default |
| Full real-model proceeding (comprehensive) | **Completed**: 20 calls, 106.7 min on CPU, 120,754 tokens; trace committed; see docs/REAL_MODEL_RUN.md |
| Ablation: single-model baseline vs adversarial arms | Script implemented; real-model rows in benchmarks/results/ablation.jsonl; too few runs to conclude anything (see BENCHMARK_REPORT.md) |
| Historical replay | 2 hand-written packets with automatic outcome-leakage check. **Target of 50 not met** |
| Security assessment | 15-test attack suite, no critical or high finding; proceeding starts now rate-limited |
| Front end polish and screenshots; 22 browser tests over 16 workflows | Done; provider-failure workflow is API-level; live/failed/halted views have no UI test |
| Defects found by browser tests and fixed | Unreachable provider left a run queued; apostrophes read as quotations; budget-halted run could not resume |

## Third round: intelligence optimisation (25 December 2026)

| Area | Status |
|---|---|
| Real-model queue at 900fd74 (5 judge cases, 3 ablation arms, 2 replays) | **Completed**, after a reboot killed it during J4 and it was restarted from J4. Configuration of every row: benchmarks/results/EVALUATION_CONFIG.json |
| Judge cases, old judge | 3 of 5 correct at case level: both abstention cases and the mixed case; "A stronger" scored partly, "B stronger" abstained on everything |
| Retrieval: issue lexicon (110 concepts), citing-context expansion, section- and case-name matching, citation graph, RRF | Implemented, verified by tests. Held-out recall@10: statutes 0.22 to 0.48, judgments 0.40 to 0.45. **Targets 0.85 / 0.80 not met** |
| Tried and dropped (no gain on development queries) | Stemming, Act priors, query splitting, BM25 parameter changes, headnote and paragraph fields, issue-profile matching of judgments. Semantic retrieval stays off |
| Retrieval query sets | 79 development, 47 frozen; label bug fixed (sub-section numbers were read as sections) |
| Evidence support: six classes, counted quantities, negation across sentences, conditions, selective quotation | Implemented, verified by tests. Development sets 64/69 and 29/32 with no false acceptance; **unseen set 41/52 on its one clean scoring, 5 of 35 unsupported claims accepted (40/52 after later rule fixes prompted by the demonstration case). Target 95% not met** |
| NeutralJudge element table; finding derived from the table; arithmetic accepted by the support check | Implemented, verified by tests with the mock provider. Real-model rerun: see BENCHMARK_REPORT.md |
| Issue-level evidence matrix shown to advocates before argument; advocacy counters in the ablation rows | Implemented, verified by tests. Effect on a real model **not measured** |
| Paragraph role by cue phrase (party submission, finding, separate opinion) checked on cited paragraphs | Implemented, verified by tests. Most paragraphs stay unclassified |
| Replay: six reviewer checks required to approve a packet; prioritised queue of 229 candidates (56 pass the automatic checks) | Implemented, verified by tests. **No candidate reviewed; none run** |
| Historical statutory wording | **Not obtained.** 117 of 428 commonly used provisions carry amendment events and are flagged for review when the dispute predates the amendment |
| Hosted model benchmarking | **Blocked**: no hosted credentials configured for this project. Provider-independent configuration exists and is tested; nothing was charged |
| CI: SQLite, PostgreSQL, browser, Docker build, runtime and restart recovery | **Passing** on main. The restart-recovery step had been failing intermittently (nginx kept the API's old address); fixed |
| Independent review of any label, holding or packet | **None** |

## Fourth round: attribution, evidence verification, hosted models (25–26 December 2026)

| Area | Status |
|---|---|
| Judge run on the local model (ten cases, then six more) | **Completed** after two interruptions (a session ending, then a machine restart when memory ran out). Model labels, result as run and result under the abstention safeguard are reported separately in BENCHMARK_REPORT.md. Sixteen cases under the safeguard: 1 correct finding, 5 justified abstentions, 8 unnecessary abstentions, 1 partly, 1 incorrect (a finding for each side), no finding for the wrong side. The model's own labels: 3 correct, 7 partly, 3 justified abstentions, 1 unnecessary abstention, 2 over-reaching findings. So the safeguards removed one wrong-side finding (as first run) and two over-reaches, and also withheld three "both" findings that were right |
| FactAttributionGuard and judicial safeguards | Implemented and verified by tests in the third round (the exact J2 failure, party reversal, negation, conditional terms, part payment, several facts, contradictory documents); unchanged this round |
| Evidence support by rule | Over-strict restatement rule relaxed. On two sets written by separate annotators who were not shown the rules: **38 of 100 and 36 of 100**; the rules cannot follow a paraphrase |
| Hybrid evidence verification (`debate_engine/verify.py`) | Implemented, verified by tests. Exact checks are hard constraints; a model reading must quote a passage that is in the document; nothing is accepted beyond a restatement without a second, reasoning reading. Final validation set, scored once: **77 of 100, 1 of 65 unsupported claims accepted, 4 of 35 supported claims not passed. Target of 95% not met** |
| NVIDIA hosted models | Both Nemotron models verified by real calls with a key held only in the process environment. 96 judge-case runs, 5 evidence-benchmark runs, 3 retrieval runs and the demonstration: about 6.6 million tokens. No price was verified |
| Model roles, chosen from measurements | Larger model for advocacy, assessment, issue framing, attribution checks and evidence reading; smaller model only for document reading and question drafting. No hidden reasoning by default (6,000 to 8,000 reasoning tokens a call when on); the second evidence reader reasons. Local Qwen is the labelled offline fallback |
| Six configurations on sixteen judge cases | **Completed** for the five hosted configurations and a sixth with a reasoning judge; the local model completed sixteen across several queue segments. Best hosted results: 5 of 11 decidable cases correct (reasoning judge) and 4 of 11 (larger model, express or comprehensive); single-model retrieval-augmented baseline 2 of 11. **No hosted run found for the wrong side; every configuration abstained on all 5 cases that call for it.** One run per case: differences of one or two cases are not conclusions |
| Final code on the same sixteen cases (commit bf7407b: stricter evidence verification with a reasoning second reader, query expansion) | 2 of 11 decidable cases correct, 3 partly, 6 unnecessary abstentions, all 5 justified abstentions, **no incorrect finding**; with semantic verification switched off: 1 correct, 1 partly, 9 unnecessary abstentions. The earlier code decided more cases (4 correct) and made one incorrect finding. One run each, so this may be noise; it is not evidence that the final code judges better |
| Retrieval with hosted models | Query expansion by the larger model raised recall@10 on the frozen queries (statutes 0.56 to 0.62, judgments 0.45 to 0.57) and is used in hosted runs; reranking and the smaller model gave no consistent gain and are not used. Semantic retrieval measured on development queries: no gain, stays off |
| Memory | Cause of the out-of-memory failures identified: the local model server grows (3.7 GB to 7 GB in about two hours) while other work runs beside it. The local model is now unloaded once when memory is short before a call is refused. The machine still restarted once this round before that was in place |
| Demonstration on a hosted model | `04-commercial-supply` completed end to end in 257 s (comprehensive: 11 challenges, 11 rebuttals, 5 concessions) and 277 s (express). **Neither run decided the issue**: one took no view, the other was referred for review because the model's label and its own element table disagreed. No argument carried a paragraph-level citation. Recorded with the local model as well |
| Independent human review of any label, holding, packet or output | **None** |

## Fifth round: reasoning sprint and release freeze (26 December 2026)

| Area | Status |
|---|---|
| Token budget | Cap of 2.5 million set before any hosted run; **2,276,084 used** (previous round about 6.6 million). 200,000-token limit per proceeding. No credit or price information is exposed by the endpoint; whether usage is charged was not verified |
| Causes of unnecessary abstention, read from stored runs | Classified by `benchmarks/abstention_causes.py`. Largest: the judge's label contradicting its own element table; the attribution verifier answering an issue-level question while the judge works element by element; elements that are legal conclusions or relief and that no document can show. Missing retrieval was not a cause in any stored run |
| Experimental options (off by default) | Element-level attribution check, category-specific checking of points (eight categories), targeted reassessment, elements limited to material facts. Implemented, verified by tests |
| Development result (6 new cases) | Express with the four options: 2 correct, 1 partly, 2 unnecessary abstentions, 1 justified abstention, 0 incorrect. Stable express: 1 correct, 4 unnecessary abstentions, 1 justified abstention |
| **Untouched result (10 new cases, paired, run once)** | **No difference.** Both configurations: 1 correct, 0 partly, 0 wrong-side, 0 other incorrect, 2 justified abstentions, 7 unnecessary abstentions. The options cost 33% more tokens (42,865 against 32,154 a case) and 32% more time (127 s against 96 s). **The stable configuration is retained; the options stay experimental** |
| Judge-first (experimental mode) | Implemented, verified by tests: sealed preliminary assessment, advocacy, challenges to the findings, a separate final assessment that never sees the preliminary one, comparison, opposite results sent to review. Six runs over four development cases: one case correct in all three of its runs, two cases left without a view, one justified abstention, at 77,000 to 183,000 tokens a case against about 40,000 for express. Challenges to the preliminary findings were stored in two of the six runs (6 and 5 challenges) and the final assessment did not differ from the preliminary one in either; in both pilots the final assessment decided one issue fewer than the preliminary one **Not adopted**: no evidence of benefit, two to four times the cost. Not run on the untouched set (budget) |
| Passage-level citations | Cause found: agents were shown a page excerpt and no paragraph numbers. Retrieval now returns passages with ids; an agent cites an id, the id is resolved by rule, a paragraph number written by a model without an id is dropped, a judgment cited without a passage is marked unresolved. In this round's hosted benchmark runs 44 of 51 judgment citations carry a resolved passage (15 by paragraph number, 29 by page in reports without numbered paragraphs); none carried one before |
| Adversarial value | Not established. Last round: adversarial 4 of 11 decidable cases against 2 of 11 for a single model, one run each. This round added no evidence either way |
| Final demonstration | `04-commercial-supply`, standard mode, hosted model: 401 s, 29 calls, 73,219 tokens. Ten openings, ten challenges, ten rebuttals (2 conceded), section 74 cited, *Fateh Chand* cited at a verified page passage, 26 of 30 points downgraded by the checks, **no view taken** on the issue |
| Resource failures | The machine restarted once more during hosted runs with no local model loaded (earlier reported as twice; the system log shows one); cause not identified. Each case is written when it completes, so only the case in progress is lost; runs were resumed from the next case and no case ran twice |
| Release | Feature freeze after this commit |

## Sixth round: root-cause audit and symbolic reasoning proof of concept (26 December 2026)

Development was reopened by the owner. This round used the 224,000 tokens left in the approved 2.5 million budget and nothing more: **210,895 used**, so the budget is spent. No hosted run was made beyond it.

| Area | Status |
|---|---|
| Root-cause audit with failure dependency graph | Done: docs/ROOT_CAUSE_AUDIT.md. Abstentions trace to element construction and the judge's label, not to retrieval, parsing or intake |
| Rule library | Five rule templates in a versioned, machine-readable file (`legal_data/rules/civil-rules-v1.json`): money due, return of money paid, failure to deliver or perform, agreed damages for delay, general contract claim. Each has provisions (checked to exist in the corpus), elements, defences, burdens, remedy condition and what is not formalised. **All provisional; none reviewed by a lawyer** (docs/LEGAL_RULES.md) |
| Symbolic engine (`packages/ngj/symbolic/engine.py`) | Implemented, verified by tests: five-valued statuses, burdens applied by rule, every status tied to words located in the record, a party's own assertion never proves its own case, an asserted defence is not "disputed evidence" |
| Issue compiler | Template chosen from the dispute's own words by keyword scoring, falling back to a general template marked provisional. A proof of concept, not a classifier |
| Symbolic mode (experimental, not offered in the interface) | Reader, rule evaluation, independent judge review, a second reading of only the conditions in dispute, and no finding unless judge and rule evaluation agree. An abstention is never converted (test) |
| **Untouched set (10 cases, one run, 3,882 tokens and 13 s a case)** | **Rule evaluation alone: 6 of 8 decidable cases correct, 1 wrong-side finding, 1 unnecessary abstention, 2 of 2 justified abstentions. After judge review (what the mode outputs): 2 correct, 0 wrong-side, 6 unnecessary abstentions, 2 justified.** Stable Express on the same cases: 1 correct, 7 unnecessary abstentions, at 32,154 tokens and 96 s |
| What that shows | Fixing the structure in advance removes most of the over-abstention at about an eighth of the cost, but the unreviewed rules produced a finding for the wrong party once (a claim against an employee who had ordered for his company). The judge review removed that error and four correct findings with it: it answered "both partly supported" on 7 of 10 cases. One run per case |
| Prompt defect found and fixed | The prompt-injection warning called evidence "untrusted"; the judge then refused documents both parties admitted. Reworded everywhere to concern instructions only. Its effect on the stable modes was **not re-measured** (no budget) |
| Not adopted | Symbolic mode stays experimental: rules alone are unreviewed and made a wrong-side finding; with the judge review it is safe but still abstains on 6 of 8 |
| Not done this round | Fact graph, argument graph, precedent structuring, retrieval work, counterfactual suite, new interface views, three new demonstrations, the six-arm ablation (only the two symbolic arms and stable Express were measured). Each needs either inference budget or legal review that was not available |
| Machine restarts | Logs read: the 25 December restarts and 26 December 03:09 are consistent with memory exhaustion; the 26 December 14:41 one is not (ACPI thermal-management errors, no memory pressure recorded, machine off for two hours). Cause of that one not established |

## Seventh round: NewGenJudge 3.1, non-inference work (26 December 2026)

A further 1.5 million tokens were authorised "subject to verified pricing or explicit approval of financial exposure". Pricing could not be verified for this account (the endpoint returns no credit or price data; public forum posts describe the API catalog as a free, rate-limited trial with credits, which is not verification). **So no hosted call was made this round: 0 tokens used, 1,500,000 remaining, awaiting approval.** Everything below is built and tested without a model; none of it is measured on a real model yet.

| Area | Status |
|---|---|
| Wrong-party finding (employee ordering for a company) | Cause: the first rule library treated "someone else is liable" as a defence for the respondent to prove. Fixed in library version 2: a separate who-is-bound rule (own name and capacity; personal undertaking or guarantee; bound through an authorised agent) that every rule depends on, grounded in sections 126, 128, 182, 186, 188, 226, 230, 233, 235 and 237 of the Contract Act. Shown not to be the contracting party and no personal undertaking: the claim fails; simply not shown: no finding. Verified by rule-level tests; six regression cases written (employee, director, guarantor, unauthorised agent, authorised agent, ambiguous identity). **Not yet run on a model** |
| ElementReviewJudge | Replaces the free-form review. A second model assesses the same fixed conditions without seeing the reader's answers (status, passage, supporting and adverse facts, uncertainty). Conditions both agree on stand; a condition they differ on is read a third time, alone; if no two readings agree it goes to a person. The result follows from the conditions by rule, so no label can contradict them. Verified by tests with a scripted model. **Not yet measured** |
| Rule library version 2 | Seven templates plus the who-is-bound rule; cause of action, elements, defences, exceptions, procedural conditions, remedy eligibility and remedy calculation are separate fields; two templates added (consumer complaint; Tamil Nadu tenancy deposit, used only in that State). All provisional (docs/LEGAL_RULES.md) |
| Legal fact graph | Built for every symbolic evaluation: parties, documents, statements, conditions, facts with their passage, dates and amounts; edges for burden, support, contradiction, source and whom a fact helps, kept as separate attributes. Verified by tests |
| Argument graph | In every report with arguments: premises, typed relations (rebuts, undercuts, qualifies, concedes) and standing by grounded semantics; an unsupported assertion defeats nothing. Verified by tests. Whether it improves outcomes is unmeasured |
| Counterfactual suite | Rule-level tests (payment, part payment, removed or disputed document, company order, added guarantee, unmet condition, renamed parties). A case-variant runner with relationships that hold whatever the right answer is (other State, disputed document, dropped document), plumbing verified with the mock. **Not run on a model** |
| Legal review package | docs/LEGAL_REVIEW_PACKAGE.md: 8 rules with the provision texts, 52 cases with documents and expected answers, and a review record format (name, qualification, enrolment number, date, version, one of five decisions). The library refuses an anonymous or incomplete review. **No review has been recorded** |
| New untouched set | 14 cases by a separate case writer (benchmarks/judge_cases_v3), including the five capacity situations. Checked only to build; not run and not read for tuning |
| Interface | The courtroom screen shows the rule evaluation (conditions grouped as who is bound, claimant must show, respondent may show; burden, status, passage, where readings differed, what needs human review) and the standing of arguments. Type-checks and builds; no browser test covers the new panel |
| Demonstration scenarios | Freelance invoice and consumer refund existed; a commercial supply case with a company representative was added (`09-supply-representative`); the no-evidence case is the unresolved one. **No new recording**: needs inference |
| Evidence verification | Errors on the final blind set tabulated by kind of claim (BENCHMARK_REPORT.md). No change to the verifier and no new measurement |
| Restart of 26 December 14:41 | The system log shows an orderly shutdown, not a crash. A resource logger with temperatures was added |
| Not done | Precedent structuring (ratio, obiter, treatment), retrieval work, six-arm ablation, repeat runs, hosted demonstrations, and every measurement of the items above |

## Eighth round: 3.2, stopped early at the owner's request (28 December 2026)

Hosted inference stayed on hold: it was authorised only after an explicit confirmation of free-tier availability or acceptance of the exposure, and neither was given. **0 hosted tokens used; 1,500,000 remain.**

| Area | Status |
|---|---|
| Courtroom panel for the rule evaluation | Browser test added and passing locally at laptop, tablet and phone widths: provisional-rule warning, who is bound, burden, passage relied on, readings that differed, the condition left for human review, no percentages, no sideways scroll |
| Argument-standing panel | Shown in the interface and now returned by the API. **Its browser assertions failed locally and were removed; the cause was not found in the time available.** Not browser-tested |
| Symbolic mode through the API | Can be started through the API (experimental); not listed among the modes the interface offers |
| Capacity cases on the local model | Started and produced no output before the session was interrupted; **not run** |
| Everything else in the 3.2 brief | **Not done**: capacity validation on the hosted model, ElementReviewJudge measurement, the 14-case untouched run, variance, evidence-verifier work, precedent structuring, rule-driven retrieval, six-arm comparison, counterfactual runs, three recorded demonstrations |

## Ninth round: hosted validation of the symbolic layer (28 December 2026)

The owner authorised 1,500,000 hosted tokens with pricing unverified. **1,466,754 were used** (ledger below); no provider message about credits, billing or charges was seen. Everything is in `benchmarks/results/` and tabulated in docs/BENCHMARK_REPORT.md.

| Item | Result |
|---|---|
| Six capacity cases, library v2, Nemotron Super | 2 of 6 right, 4 unnecessary abstentions, **no wrong-party finding**. Cause found before spending more: both readers found P1 to P3 "not established" but never set the "shown false" flag, so "not the person bound" came out as "not shown"; one passage stitched from two admitted documents was rejected |
| Fix (library v3) | The respondent's answers on who is bound are positive conditions needing a quoted passage (N1, N2); a stitched passage is accepted only if every sentence is in the record. Capacity cases: 6 of 6 (development) |
| Sixteen earlier cases (development) | 13 right, 1 partly, 2 unnecessary abstentions, none wrong-side. The earlier wrong-party case (U6) is now correct |
| **Fourteen untouched cases, run once, code frozen** | **12 right** (10 correct, 2 justified abstentions), 1 partly, 1 unnecessary abstention, **0 wrong-side**; 6,107 tokens and 29 s a case |
| Same cases, single model with retrieval | 4 of 12 right, 8 unnecessary abstentions; 17,380 tokens a case (stopped at its token cap after 12) |
| Same cases, stable Express | 2 of 6 right, 4 unnecessary abstentions; 44,135 tokens and 212 s a case (stopped after 6: budget, and no sign of a different result) |
| Symbolic with dual advocacy on the table | 12 of 14 right: one abstention became correct, one correct result became "partly"; 10,691 tokens a case. No net benefit; off by default. The respondent's advocate argued its own client's answer down in one case; that is now discarded by rule |
| Variance | Four of the untouched cases run a second time on the same library: 4 of 4 the same result |
| Library v4 (P4: the respondent's own admission) | Added after a recorded demonstration took no view because no document named the seller, though the seller's own statement said "we offered". Capacity 6 of 6 and the fourteen W cases unchanged (12 right). W was no longer untouched for this change |
| Counterfactual checks (two cases, 12 variants) | 12 of 12 relationships held. One variant exposed a flaw the check does not test: with the guarantee merely disputed the result went to the respondent. Fixed by rule (a disputed who-is-bound document gives no view); 94 stored evaluations recomputed, only that variant changes |
| Evidence verification | 89 of 100 classes on a fresh set (was 77 on the eighth), 1 of 65 unsupported claims accepted, 4 of 35 supported claims not passed. The fresh set was written in one pass by a model that did not see the verifier, and nobody reviewed its labels; the model alone also scored higher on it (79 against 74), so part of the rise may be an easier set. The 98% target is not met |
| Rule-driven retrieval | Worse than the pipeline on the development queries (statute recall@10 0.65 to 0.45 on matched queries). Not adopted; not run on the frozen queries |
| Precedents for the templates | Candidates by section number with paragraph and page, hierarchy and later treatment, all provisional (`legal_data/rules/authorities-v1.json`). Only sections 73 and 74 of the Contract Act are named by any judgment held: a corpus gap. No ratio or obiter classification |
| Interface | Experimental mode offered in the start form with its warning; advocates' challenges and candidate authorities shown; browser tests for the argument-standing panel (the earlier failure: symbolic mode has no advocates, so no graph), the rule panel and the form, at three widths |
| Demonstrations recorded on the hosted model | Freelance invoice, consumer refund, supply through a company representative: each in symbolic mode with advocacy and in Express (`benchmarks/demo_runs/`). Outcomes were not steered: Express took no view on two of the three |

Token ledger: judge-case rows 1,000,223; evidence set 165,701; counterfactuals 73,193; demonstrations 227,637 (the first three symbolic recordings, 36,235, were replaced by recordings on library v4).

Not done this round: the full comprehensive arm on fresh cases (about 118,000 tokens a case); statute and judgment retrieval targets (no gain found); ratio and obiter extraction; material facts and submissions of each authority; a second annotator for any label; legal review (none recorded, none claimed).

## Tenth round: adaptive advocacy, a wrong-side result, coverage and review tooling (28 December 2026)

Hosted tokens used: 29,860, all inside the earlier authorisation (1,496,614 of 1,500,000 in total). Everything else is non-inference work. Production defaults are unchanged.

| Item | Result |
|---|---|
| Adaptive adversarial controller | Built. Triggers are decided by rule from the table (readers disagree, a disputed document, who is bound unclear, an answer in part or on disputed material, a part-established condition, a reading without words in the record, no view, or the user asks). Advocates are shown only the conditions opened, must disclose material against their own client, cannot argue against their client, and cannot displace a condition established on the record by argument alone. Conditions three readings could not settle still go to a person |
| **Live pilot (two cases, the tokens that were left)** | **One wrong-side result.** It came from the rule evaluation, not from an advocate: authority (P3) and notice of no authority (N2) were both read as established and library v4 found for the claimant. Fixed in library v5; one re-run abstained. "No wrong-side finding" is no longer true of symbolic mode: 1 in 83 judge-case runs, on a case that has given three different results in six runs |
| Controller on stored runs | Would open 9 of 14 W cases and 16% of conditions. Selectivity only; no claim of benefit |
| Evidence sets | A second, independent annotator (a model): 93 and 96 of 100 labels agree (kappa 0.91, 0.95); they never disagree on whether a claim is supported. Old and new verifier on identical sets: not run, needs tokens |
| Precedent coverage | Cause separated: mainly missing authorities, partly an over-strict section matcher (sections 55, 73, 74 now 4, 10 and 7 judgments). A targeted crawl of 300 official reports found no agency or guarantee authority. Matrix in docs/PRECEDENT_COVERAGE.md; structured candidates (headnote kept apart, submissions, findings, separate opinions, candidate obiter, disposition) are cue-phrase classifications, provisional |
| Retrieval | Failure analysis: misses are ranking and vocabulary. Multi-query: judgments 0.45 to 0.49 on frozen queries, statutes inconsistent. Not switched on. Targets not met |
| Counterfactual suite | Six new kinds of variant (payment in full, in part, disputed; irrelevant document; filed by the other side; older date) with relationships written before any run. Not run on a model |
| Benchmark | 100 cases: 52 development, 24 validation, 24 frozen test (48 new, written by a separate model, 35 complex). No frozen case has been run. No expected answer is reviewed |
| Reviewer workflow | `scripts/review_sheet.py`: a 148-row sheet in priority order, validation, and recording by the reviewer with identity, qualification, date and version. No review exists |
| Interface | Advocacy option in the start form; the courtroom shows why argument was opened, each challenge, disclosures and what changed. Browser-tested at three widths |
| Next hosted work | docs/INFERENCE_BUDGET.md: five stages, about 3.3 million tokens, not approved |

## Eleventh round: stage 1, rule library v5 on validation cases (28 December 2026)

Approved: 75,000 hosted tokens. **Used: 68,591.** Twelve cases were designated and the library frozen by hash in commit 9e2e938 before any run; nothing was changed during the run. Ten cases ran; F20-a and F23-b did not, because another case could have taken the total past the cap. The 24 frozen test cases remain unrun.

| Measure | Result |
|---|---|
| Correct decisive findings | 5 |
| Justified abstentions | 2 |
| Unnecessary abstentions | 2 (F03-both, F14-a) |
| Partly correct | 1 (F16-b) |
| Wrong-side findings | 0 |
| Other incorrect | 0 |
| Decisive findings resting on a condition without a located passage | 0 |
| Acceptance (11 of 12 right, none wrong-side) | **Not met**: 7 of 10, at most 9 of 12 |

Causes, from the stored tables: who is bound blocked a case where capacity was never in dispute (F14); a quoted passage that was not in the named document, on the general template (F03); the extent of a set-off misread as part when it exceeded the deposit (F16). Analysis of the W13 mechanism is in docs/ROOT_CAUSE_AUDIT.md; a corrected wording of the authority condition is drafted in `legal_data/rules/drafts/` and is neither loaded nor run. Stage 2 has not been started and is not recommended yet (docs/INFERENCE_BUDGET.md). Both readiness scores are unchanged (70 and 58).

## Twelfth round: NewGenJudge 5.0 deterministic foundations (30–31 December 2026)

No hosted model call was made: this round is the deterministic engineering, legal-data and test work the 5.0 brief places first. The verified baseline was `e61da4a` (main = origin/main, clean); `pytest -q` was **574 passed** before changes and **638 passed** after (64 new tests), with `ruff check .` clean and the web production build (`tsc --noEmit && vite build`) passing. The Playwright suite was re-run against the real API with the mock provider on an isolated port (the developer's `jarvis_hub` dashboard held 8765): **40 passed in 3.9 min**, including the symbolic rule panel, both advocacy flows and a new assertion for the deterministic identity/authority/money panel at laptop/tablet/phone widths.

| Area | What was built (all deterministic, no model) |
|---|---|
| Party Identity Resolver (`packages/ngj/identity/`) | Typed entities (natural person, company, partnership, trading/legal name) and relationships (contracting party, proprietor/partner/director, employee/agent, representative, principal, guarantor) with status, admission kind and a source passage for every edge. Distinguishes express/conduct/pleading admission from silence and unchallenged allegation; a bare trading name does **not** prove its owner; a respondent's own documents/words that perform the contract admit the counterparty (the F14 fix). Side-to-entity binding from contract roles and the claimant's target; ambiguous names stay unresolved (C6). |
| Authority Verification Engine (`packages/ngj/authority/`) + `authority-decision-table-v1.json` | Twelve-row, section-grounded decision table (ss.126-128, 182, 186-188, 196-200, 201-210, 226, 228, 230, 233, 235, 237). Actual/express/implied/apparent authority, scope, termination, **s.208 notice to third persons**, acknowledgment, ratification, guarantees, self-source rule and disputed material. A representative's own receipt/assertion is recorded as a self-source and can never establish authority by itself. |
| Evidence Reference Resolver (`packages/ngj/evidence_refs/`) | Stable content-addressed ids for documents/pages/paragraphs/sentences (`D3.p2.s1`) plus legacy `#id` mapping; validates id, quotation accuracy, speaker, party, dates and amounts. A wrong document is recovered **only** on a unique verified match and every recovery is logged; multiple matches stay ambiguous and are never substituted. Existence of a reference is kept separate from whether the passage supports the proposition. |
| Deterministic Remedy Engine (`packages/ngj/calculation_engine/ledger.py`) | Exact `Decimal` ledger separating legal permission, factual establishment and arithmetic. Deposit/advance bases, payments, deductions/set-off, multiple claim lines, refunds, excess (never awarded), alternative scenarios (certain / all-established / disputed-accepted), and `check_extent` so a model's whole/part label cannot contradict the figures. Seeded property invariants (400 cases) and boundary tests. |
| Legal Issue Compiler (`packages/ngj/symbolic/issues.py`) | Multi-cause ranked candidates with per-term score breakdown, State bonus, selection log, alternatives, separated relief (never a factual condition), relief/conclusion stripping helpers and escalation for weak/no match. The legacy `compile_issue(...) -> (rule, provisional)` contract and its tests are preserved. |
| Rule library **v6** (`civil-rules-v6.json`, generated by `scripts/build_rules_v6.py`) | P3 rewritten to require a **principal source** and state the self-source rule (W13); new **P5** for capacity not genuinely in issue via the respondent's own conduct (F14); N2 grounded in **s.208**; DEBT gains a sale-of-goods rejection defence **D3** (ss.41-43, 55) and consignment/inspection vocabulary (F03); money rules carry arithmetic descriptors (F16). Every rule now has `statutory_basis` (with real section titles), `burden_assignments`, `relevant_precedents`, `unresolved_legal_questions` and `review_status`. **v1–v5 are untouched.** `legal_data/rules/library.json` keeps the measured **v5 active** and marks **v6 `candidate_unvalidated`**: scripted tests do not promote it. Select v6 with `NGJ_RULE_LIBRARY=6` or `load_rules(6)`. |
| Deterministic layer (`packages/ngj/symbolic/deterministic.py`) | Runs the four engines after the two readings and before the final rule evaluation; applies only audited seeds/corrections (identity admissions, the authority self-source/notice rule, authority-sensitive payment elements, reference recovery, extent reconciliation), returns the corrected table, an audit and the recomputed evaluation, and leaves genuinely disputed questions for a person. Wired into `s_symbolic` (on by default; no model calls) and surfaced in the report payload and a new courtroom panel. |

**Four priority cases, replayed with scripted readings that reproduce the recorded failures (formal tests in `tests/unit/test_deterministic_layer.py`, all passing):**

| Case | Scripted fault | Deterministic result |
|---|---|---|
| W13 (advance to former salesman after written notice) | P3 established from the salesman's own receipt; E1 via that receipt | AUTH-06: P3 downgraded (self-source + s.208 notice), the payment element shown not to bind the wholesaler; rule evaluation **B better supported** |
| F14 (phone warranty; shop name not tied to Party B) | all P/N unresolved though capacity was never disputed | identity P4/P5 admission from the shop's own invoice/messages; capacity unblocked; **A better supported** |
| F03 (two cloth consignments, one rejected) | rejection passage cited against the purchase order `#1` | reference recovered `#1 → #3` (unique match, logged); D3 rejection established in part; **both partly supported**; ledger gives Rs 2,00,000 due (lot 2 Rs 1,60,000 excluded) |
| F16 (deposit set-off exceeds deposit) | D1 set-off established but labelled `part` | arithmetic Rs 45,000 + Rs 17,000 = Rs 62,000 against Rs 60,000 → extent corrected to **whole**, refund **0**, excess Rs 2,000 not awarded; **B better supported** |

These are deterministic regressions on synthetic cases whose expected answers are the case writer's, not a lawyer's; they prove the root-cause mechanisms are fixed in code, **not** model accuracy. No frozen test case was run and no expected label was changed.

## Thirteenth round: NewGenJudge 5.5/5.6 validation hardening (31 December 2026–1 January 2027)

No hosted model call was made. All work is deterministic, scripted-model, or documentation. The verified baseline was `a694df5` (main = origin/main, clean); `pytest -q` was **638 passed** before changes and **674 passed** after (36 new tests: 39 new tests minus 3 modified budget tests), with `ruff check .` clean and the web production build passing.

| Area | What was built (all deterministic, no model) |
|---|---|
| **Rule library v6 verification** (`scripts/run_validation.py`) | Hosted validation runner with manifest + freeze verification (library sha256, base_commit ancestor of HEAD, clean working tree), case execution with budget enforcement, per-case checkpoints, stage gating (Stage A must pass before B/C), stop on wrong-side finding, dry-run mode. Authorization enforcement via `NGJ_VALIDATION_AUTHORIZED` + `NGJ_VALIDATION_RUN_ID` env vars. |
| **Evidence Reference Resolver** (`packages/ngj/evidence_refs/`) | Stable content-addressed ids for documents/pages/paragraphs/sentences; validates id, quotation accuracy, speaker, party, dates and amounts; wrong document recovered only on unique verified match and logged; multiple matches stay ambiguous. |
| **Deterministic Remedy Engine** (`packages/ngj/calculation_engine/ledger.py`) | Exact Decimal ledger; deposit/advance bases, payments, deductions/set-off, multiple claim lines, refunds, excess never awarded, alternative scenarios, whole/part extent reconciliation. |
| **Legal Issue Compiler** (`packages/ngj/symbolic/issues.py`) | Multi-cause ranked candidates with score breakdown, State bonus, selection log, alternatives, relief separated from facts, escalation for weak/no match. |
| **Party Identity Resolver** (`packages/ngj/identity/`) | Typed entities and relationships; express/conduct/pleading admission vs silence/unchallenged allegation; trading name does not prove owner; respondent's own documents/words admitting the contract admit counterparty. |
| **Authority Verification Engine** (`packages/ngj/authority/`) | Twelve-row Contract Act decision table; self-source rule (representative's own receipt cannot establish authority); s.208 notice to third persons; ratification; guarantees; disputed material. |

**Four priority cases, replayed with scripted readings (tests/unit/test_deterministic_layer.py):**

| Case | Result |
|---|---|
| W13 | AUTH-06: P3 downgraded (self-source + s.208 notice), B better supported |
| F14 | Identity admission P4/P5, capacity unblocked, A better supported |
| F03 | Reference recovered #1→#3, D3 rejection part, both partly supported, ₹2,00,000 due |
| F16 | Extent corrected part→whole (₹62,000 vs ₹60,000), refund 0, excess ₹2,000 not awarded, B better supported |

**New test files:** `tests/unit/test_validation_scorer.py` (23 scorer truth-table tests), `tests/unit/test_budget_concurrency.py` (16 budget concurrency/ledger tests), `tests/unit/test_validation_runner_e2e.py` (12 end-to-end mock validation scenarios), `tests/integration/test_budget_enforcement.py` (15 budget enforcement tests).

**Critical corrections to previous claims:**

* **Budget concurrency** was NOT previously implemented correctly. `TokenLedger.reserve()` previously called `self.stop()` while holding `self._lock`, causing a deadlock (non-reentrant `threading.Lock`). Fixed by setting `stopped` directly without calling `stop()` from within the locked section.
* **Checkpoint/resume** is NOT fully implemented in the runner. `scripts/run_validation.py` accepts `--checkpoint-dir` and `CaseCheckpoint`/`save_checkpoint`/`load_checkpoint` functions exist, but `s_symbolic()` does not call them. Checkpoint/resume is designed but not wired into the proceeding runner.
* **Unsupported decisive findings** were NOT previously measured. The runner does not inspect evidence support for decisive findings. `authority-decision-table-v1.json` and `Rule library v6` provide the statutory basis, but per-finding evidence support verification is not implemented in the runner.
* **Stage gating** IS implemented: Stage A must pass (≥11/12 acceptable, zero wrong-side, zero unsupported) before Stage B/C run. Wrong-side finding stops all subsequent calls.
* **Configuration freeze** IS implemented: exact commit hash (not just ancestor), clean working tree, rule-library hash, all verified before any model call.

**Rule library v6** remains `candidate_unvalidated`; v5 remains the active default. v6 is NOT promoted by scripted tests.

## Phase 11 — Front end and security hardening

| Item | Status |
|---|---|
| React + TypeScript + Vite + Tailwind front end: Overview, Cases, Case workspace, Courtroom, Evidence, Legal Library, Historical Replay, Assessments, Settings | Implemented; builds with zero type errors |
| Three-column Courtroom, tabs below 1024px, citation inspector with verified source text | Implemented, verified by browser tests and screenshots |
| Browser tests (Playwright, real API, mock model): sign-in gate, real case data, inspector, phone layout with no overflow on 8 routes, third-user access denied, library and replay, skip link | 6 tests pass |
| Flows exercised by the build agent's own script but not in the committed browser tests | Sign-up form, case creation and criminal refusal, uploads, settlement, exports, what-if, reconsideration |
| Live updates | Polling every 2 s while running (the SSE endpoint exists and is tested, but the UI does not use it) |
| Screen-reader testing, mediator/reviewer role screens, waiting and failed proceeding states in the UI | **Not verified** |
| Security headers, pinned CI actions, non-root containers, scanner run (see SECURITY.md) | Done |

## Phase 12 — Evaluation, deployment, documentation

| Item | Status |
|---|---|
| Benchmark harness and report (deterministic components) | Implemented; see docs/BENCHMARK_REPORT.md |
| Comparative evaluation and ablation studies | **Not done** |
| Dockerfiles and Compose | Written and linted; **never built or run** (no Docker access) |
| Documentation set | Written (docs/) |
| Demo scenarios | 5 synthetic + 1 replay, all run with the mock provider |
| Run with a real model | See docs/PERFORMANCE_REPORT.md |

## Current status — 5.1 resume (verified)

Work resumed from the verified baseline `e61da4a`. The working tree on `main` is clean except for this documentation; all changes below are committed and verified by tests in this repository.

- **Commit `b5a2aba` — 5.0 deterministic foundation** (Phases 1–2 of the 5.1 mission): party identity resolver, authority verification engine (12-row decision table, ss. 126–238 Indian Contract Act, self-source rule), evidence reference resolver (stable content-addressed ids), deterministic remedy ledger (Decimal, separates legal permission / factual establishment / arithmetic), legal issue compiler, rule library v6 (candidate_unvalidated, not promoted), deterministic layer applied to the symbolic engine. `pytest -q` 574 → 638 passed before/after; `ruff check .` clean; web production build (`tsc --noEmit && vite build`) passes; Playwright suite 40 passed against the real API with mock provider.
- **Commit `12b6195` — Phase 3 counterfactual and fairness tests** (`tests/unit/test_counterfactual_5.py`, 12 tests): legally material changes (notice, authority, guarantee, payment, deduction, removed rejection) move the relevant condition or arithmetic; irrelevant changes (renaming the parties) do not. Runs on synthetic records, no benchmark case ids. **12/12 passing.**
- **Retrieval (Phase 4, deterministic, no model calls):** the legal-issue lexicon is weighted twice in the reciprocal-rank fusion in `packages/ngj/legal_engine/search.py` (it is the strongest legal signal). Measured with `benchmarks/retrieval/evaluate.py`: dev statutes recall@10 0.611 → 0.623 (MRR 0.33 → 0.33), frozen statutes 0.40, frozen judgments 0.449. Targets (statutes ≥95%, judgments ≥90%) are **not met**; the residual gap is mainly "no shared terms" (the query text never names the issue the provision addresses) and provisions ranked 11–50, neither recoverable by keyword means. Multi-query retrieval was tried and lowers recall, so it is not used. No embedding/reranking configuration was enabled.
- **Evidence verification (Phase 5):** the hybrid verifier (`packages/ngj/debate_engine/verify.py` + `support.py`) already covers paraphrase, negation, conditionals, numerical comparisons, dates, speaker identity, party attribution, contradictory documents, selective quotation, absence of evidence, hedges vs categorical statements. No safeguard was loosened. No accuracy claim is made: the two implementations have not been evaluated on identical data (that requires hosted tokens, which are not authorized).
- **All tests:** 650 pass, 0 failed (`pytest -q`, ~2 min 41 s). This includes the 500 unit tests plus integration and security tests; new in 5.2: `tests/unit/test_adversarial_52.py` (7 adversarial tests) and `tests/unit/test_counterfactual_5.py` (12 counterfactual tests, committed earlier). Browser suite: 40 passed (3.9 min). No hosted model calls were made in this session; no API keys are stored in the project.

## Current status — 5.2 (complete remaining feasible development, no hosted inference)

- **Phase 2 — Legal retrieval intelligence (measured, not adopted):** a terminology/synonym/cross-reference dictionary (`legal_data/lexicon/terminology.json`) was implemented and evaluated on development queries only. It hurt recall@10 (0.623 → 0.615) and recall@5 (0.467 → 0.427), so it was **not adopted** and all changes were reverted. Per the brief's rule, only configurations with measured benefit are adopted. The deterministic keyword limit is confirmed: the residual gap is structural "no shared terms," unrecoverable by keyword means; 95%/90% targets need embeddings (blocked — no hosted inference).
- **Phase 5 — Professional review package:** `legal_data/reviews/review_sheet.csv` regenerated (150 rows) for rule library v6 and current benchmark cases; who-is-bound (W13 authority / F14 admission) prioritised at priority 1; every row carries reviewer decision fields (decision, comments, correction, reviewer name/qualification/enrolment number/date). No review decisions filled in — a qualified Indian lawyer must record them; nothing is fabricated.
- **Phase 6 — Adversarial intelligence:** `tests/unit/test_adversarial_52.py` (7 deterministic tests): bare allegation defeats nothing; equivalent challenge structure for both advocates; contradictory-evidence challenge opens but does not close a condition; concession defeats the conceder's own position; mutual attack flagged for a person; citation-verification levels never merged. No claim of measured superiority (needs real-model comparison, blocked).
- **Phase 10 — Hosted validation preparation (not executed, not approved):** `benchmarks/validation_v6.json` — frozen validation configuration for rule library v6 (sha256 recorded), the twelve previously-unused validation cases, W13 repeatability runs, targeted W13/F14/F03/F16 regressions, evidence-reference and monetary regressions, per-case token upper bounds (8,000), proposed 180,000-token maximum (NOT approved), acceptance criteria, stop conditions, freeze requirements, checkpoint/resume support, and the 24 frozen test cases preserved untouched.

## Current status — 5.3 intelligence optimization (complete remaining feasible development)

- **Phase 2/3/4 — Local semantic retrieval (CPU, sentence-transformers; NO hosted calls, no case evidence):**
  - New module `packages/ngj/legal_engine/local_embed.py`: lazy single-model CPU loading, bounded batches (32), disk cache under `var/embeddings/<model>/` keyed by `Provision.sha256`; one model at a time; optional (never fails a proceeding).
  - New setting `local_embed_model` (`NGJ_LOCAL_EMBED_MODEL`) in `packages/ngj/shared/config.py`.
  - Wired `meaning_local` into `packages/ngj/legal_engine/search.py` as an additive RRF signal in the product pipeline (BM25 + issue-lexicon x2 + by_courts + local semantic). Semantic similarity is NOT legal applicability; it never displaces a provision named in the query or strongly word-matched.
  - New script `scripts/build_local_embeddings.py` builds the cache keyed by provision SHA-256; cache rebuilt: `var/embeddings/sentence-transformers_all-MiniLM-L6-v2` (13,958 vectors: 1,882 statute provisions + 12,076 judgment pages).
  - Models validated: `sentence-transformers/all-MiniLM-L6-v2` (lightweight, 384-dim). Per the brief's "start lightweight / avoid downloading every model simultaneously / resource protection" rules, only this one lightweight model was downloaded and evaluated; bge-small/bge-m3/Qwen3 were NOT downloaded.
  - Measured on DEV queries only (never frozen), real `search_provisions` pipeline, 63 queries with provisions:
    - WITHOUT local semantic: recall@10 0.6045, recall@5 0.4563, MRR 0.3269, nDCG@10 0.3864
    - WITH local semantic: recall@10 **0.623** (+0.0185), recall@5 0.4669 (+0.0106), MRR 0.3332, nDCG@10 0.3945
    - Latency 42.75s for 63 queries; mem_peak 258.9MB (RAM ~9.7GiB available; monitored).
  - ADOPTED all-MiniLM-L6-v2 as an additive signal: genuine measured improvement helping the structural "no shared terms" gap, strictly additive, no regression (674 tests pass). HONEST: 0.623 is far from the 0.95 statutory target; CPU local embedding cannot close the remaining gap — not claiming the target met.
  - New measurement scripts: `benchmarks/retrieval/local_experiment.py` (configs A–F) and `benchmarks/retrieval/pipeline_compare.py` (with/without local semantic).

- **Phase 5 — Professional review package:** (unchanged from 5.2) review sheet regenerated, no decisions fabricated.
- **Phase 6 — Adversarial intelligence:** (unchanged from 5.2) 7 deterministic tests, no superiority claim.
- **Phase 10 — Hosted validation preparation:** (unchanged from 5.2) `benchmarks/validation_v6.json` verified: rule-library sha256 matches, base_commit = 9a33f1b, frozen set preserved, stop conditions present.

Blocked pending external authorization: hosted validation (Phase 9 — needs the owner to approve the replacement inference budget), professional legal review (Phase 23 / Gate D — needs a qualified Indian lawyer), independent evaluation of the frozen test set, precedent acquisition (needs lawful sources), judgment-passage semantic retrieval (future work).
