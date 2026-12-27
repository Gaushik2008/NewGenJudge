# Performance report

All times below were measured on the development laptop: 8 CPU cores, 15 GB RAM, no GPU, Ollama running `qwen3.5:4b` with a 16,384-token context (`ngj-qwen3.5-4b-16k`). **No hosted provider was available, so hosted inference has not been measured at all.** The mode targets (express 1–3 minutes, standard 5–10 minutes) are targets for a fast hosted provider and are unverified.

## Measured: local CPU, real model, scenario 01-freelance-payment

| Mode | Model calls | Wall time | Tokens | Source |
|---|---:|---:|---:|---|
| baseline (single model + retrieval; ablation control) | 2 | 3.9 min | 5,728 | benchmarks/results/ablation.jsonl |
| express | 4 | 9.6 min | 14,401 | benchmarks/results/ablation.jsonl |
| standard | 8 | not run on the real model | | |
| comprehensive | 20 | 106.7 min | 120,754 | docs/REAL_MODEL_RUN.md |

- The comprehensive run shared the machine with test suites and browser tests for much of its length; single calls ranged from 2 to 20 minutes. It is an upper bound for this hardware, not a clean benchmark.
- One run per mode. No variance is reported because there is nothing to compute it from.
- Cost: local inference, so no provider charges. Cost per proceeding on a hosted provider = tokens × that provider's price; with the token counts above this can be worked out for any price list, but none was measured.
- Schema repairs (the model having to be re-asked for valid output): 0 in the baseline and express runs. Not recorded for the comprehensive run, which started before that counter existed.

## Measured: evaluation queue of 25 December 2026 (commit 900fd74, same model, CPU only)

| Run | Mode | Model calls | Tokens | Wall min | Note |
|---|---|---:|---:|---:|---|
| Judge case J1 | express | 7 | 25,364 | 39.9 | machine shared with test runs |
| Judge case J2 | express | 6 | 19,345 | 26.6 | shared |
| Judge case J3 | express | 6 | 19,779 | 13.8 | |
| Judge case J4 | express | 7 | 18,955 | 12.4 | |
| Judge case J5 | express | 6 | 19,740 | 17.1 | |
| Ablation, 01-freelance-payment | baseline | 4 | 13,615 | 10.0 | |
| Ablation, 01-freelance-payment | express | 7 | 26,310 | (73.4) | not a latency figure: the machine was swapping for about 53 minutes of it |
| Ablation, 01-freelance-payment | standard | 11 | 51,648 | (102.1) | not a latency figure, same cause |

- Express on this hardware: 12 to 17 minutes when the machine is otherwise idle, about 19,000 to 26,000 tokens.
- Standard costs roughly twice the tokens of express. On this model and this one scenario it produced the same number of findings taking a side (one) and three times the arguments, 16 of 26 downgraded by the support checks. One run per arm; see BENCHMARK_REPORT.md.
- The model server's memory grew from about 6.8 GB to 10.6 GB over four hours of continuous use and exhausted the machine; unloading the model between batches (`ollama stop <model>`) returns it.
- The citing-context retrieval index adds a few seconds at first use (1 s of regex over 12,071 pages plus tokenising); an earlier version that ran every citation pattern took 27 s and was replaced.
- Retrieval itself: about 0.07 s for provisions and 0.05 s for judgments per query once the indexes are built.

## Measured: hosted NVIDIA models, sixteen judge cases (26 December 2026, commit f0cfa14)

Means per case, one run per case. Wall time includes rate limiting at 12 requests a minute per process. Cost is not shown: no price was verified.

| Configuration | Mode | Model calls | Wall s | Tokens | Structured-output repairs (16 cases) |
|---|---|---:|---:|---:|---:|
| Smaller model only | express | 8 | 53 | 19,185 | 0 |
| Larger model only | express | 12 | 88 | 26,064 | 1 |
| Larger + smaller (attribution and evidence reading on the smaller) | express | 13 | 86 | 26,124 | 1 |
| Single model with retrieval | baseline | 4 | 32 | 10,748 | 2 |
| Full adversarial | comprehensive | 47 | 290 | 116,152 | 2 |
| Larger + smaller, judge reasons first | express | 11 | 340 | 64,306 | 34 |

- **Final code (commit bf7407b), larger model, express:** 234 s and 38,899 tokens a case on the same sixteen cases, against 66 s and 20,608 tokens with semantic evidence verification switched off. The reasoning second reader is the difference.
- **Hidden reasoning is the cost.** At the endpoint's default effort one express case took 497 s and 97,907 tokens (a single exploratory run); a trace showed 6,000 to 8,000 reasoning tokens on every call, at "low" as well as at the default, and answers cut off at the token limit. With reasoning off the same calls take 2 to 20 s. The preset therefore runs without it, re-asks a cut-off answer with a larger limit, and lets named agents reason (`NGJ_LLM_DEEP_AGENTS`).
- **The second evidence reader reasons** and is the slowest part of a hosted run: in the demonstration 4 such readings took 134 s of 277 s.
- **Demonstration, `04-commercial-supply`, larger model:** comprehensive 257 s, 34 model calls, 127,578 tokens; express 277 s, 19 calls, 47,584 tokens (express was slower because four second evidence readings reasoned; the comprehensive run had none). Loading the legal corpus into a fresh database took several minutes before that and is a one-time cost.
- **Two timings in the result files were corrected**: the system clock was stepped forward 19,800 s during two runs; the step is subtracted and the recorded value kept beside it.
- Standard mode on hosted models was not benchmarked.

## Measured: reasoning sprint (26 December 2026), hosted larger model, new cases

Means per case, one run per case, second evidence reader not reasoning (to stay in budget).

| Configuration | Cases | Model calls | Wall s | Tokens |
|---|---|---:|---:|---:|
| Stable express | 10 untouched | 14 | 96 | 32,154 |
| Express with the four experimental options | 10 untouched | 20 | 127 | 42,865 |
| Stable express | 6 development | 18 | 134 | 39,701 |
| Express with the four options | 6 development | 18 | 94 | 37,496 |
| Judge-first, adaptive debate, three options | 4 development | 41 | 257 | 106,870 |
| Judge-first pilot, no adaptive debate, evidence reader reasoning | 1 | 52 | 759 | 183,395 |
| Judge-first pilot, adaptive debate, evidence reader reasoning | 1 | 25 | 434 | 88,665 |

- Sprint total: 2,276,084 tokens against a cap of 2,500,000, counted from every run database including runs that were stopped.
- Final demonstration (`04-commercial-supply`, standard mode, shipped settings): 401 s, 29 calls, 73,219 tokens; the five reasoning second evidence readings took 256 s of it.
- Adaptive debate in judge-first (debate only issues the preliminary assessment left open, at most three challenges a side, no call when there is nothing to challenge) roughly halved its cost in the one paired pilot; it is still more than twice an express proceeding.

## Measured: the same untouched cases four ways (28 December 2026), hosted larger model

| Configuration | Cases | Mean seconds | Mean tokens | Right |
|---|---:|---:|---:|---:|
| Symbolic, two independent readings (library v3) | 14 | 29 | 6,107 | 12 |
| Symbolic with advocacy on the table | 14 | 29 | 10,691 | 12 |
| Single model with retrieval | 12 | 44 | 17,380 | 4 |
| Stable Express (smaller model for reading) | 6 | 212 | 44,135 | 2 |

Times include the provider's rate limiting while other runs shared the key; they are upper bounds. The recorded Express demonstrations took 318 to 411 s and 39,889 to 61,860 tokens.

## Measured: symbolic mode (26 December 2026), hosted larger model

| Run | Cases | Model calls | Wall s | Tokens |
|---|---|---:|---:|---:|
| Symbolic, judge not reasoning | 10 untouched | 2 to 3 | 13 | 3,882 |
| Symbolic, judge not reasoning | 6 development (last such run) | 2 to 3 | 12 | 3,973 |
| Symbolic, reviewing judge reasons | 6 development | 2 to 3 | 177 | 15,108 |
| Stable Express, for comparison | 10 untouched | 14 | 96 | 32,154 |

- A reasoning judge cost four times the tokens and ten times the time and changed no verdict on the development cases.
- Tokens this round: 210,895, all inside the 224,000 left of the approved 2.5 million. Counted from the benchmark rows; every proceeding had its own limit (12,000 to 40,000).

## Memory: what failed and what was done

- Twice on 25 December the machine (15 GB, no GPU) stopped responding and restarted during local-model runs. Both times other work was running beside the model: test suites, several benchmark processes, a browser.
- The local model server's memory grows with use: 3.7 GB after loading, 7.0 GB about two hours later, 10.6 GB after four hours in an earlier run. Unloading the model returns it and costs a reload of a few seconds.
- Controls: one local call at a time across all proceedings; a call is refused, and the proceeding halts at its checkpoint, when less than 1.5 GB is available; before refusing, the provider now asks the server to unload the model once and re-checks. During the last local runs a watchdog doing the same thing from outside fired twice (the first time at 1.5 GB available, freeing about 7 GB); the runs continued.
- A proceeding that fails or halts does not stop the application or other proceedings (tests: provider failure, budget halt, resume). A machine restart still loses the case in progress, which restarts from its last checkpoint or from the beginning in the benchmark scripts.
- 26 December 14:41: the machine went down once during hosted benchmark runs, with no local model loaded and about 4 GB free at the last check, and stayed off for two hours. The system log's last lines are ACPI thermal-management errors; there is no record of memory pressure. Cause not established (see docs/ROOT_CAUSE_AUDIT.md). Benchmark rows are written as each case completes, so each restart cost only the case in progress; runs were resumed from the next case.
- Not built: streaming of partial model output to the client (stage events stream; tokens do not), summarisation of long evidence (each document is capped at 2,500 characters in prompts and 6,000 in evidence readings).

## Where the time goes (comprehensive run, seconds per stage)

debate 2,986 (two rounds, four batches of two parallel calls) · closings 471 · openings 457 · review 402 · bias label-swap 391 · judge 378 · reverse 366 · stress 321 · cross-examination 309 · facts 202 · issues 116 · everything deterministic (intake, jurisdiction, retrieval, validation, report) under 1 second in total.

So the model is the whole cost, and the debate is half of it. On a CPU the "parallel" advocate calls do not actually overlap: Ollama processes them one after another unless `OLLAMA_NUM_PARALLEL` is raised and memory allows.

## What was done about speed

| Measure | State |
|---|---|
| Advocates prepared in parallel (threads) | Implemented; effective only when the provider serves requests concurrently |
| Modes that cut model calls from ~20 to 8 or 4 without removing safeguards | Implemented; express measured above |
| Deterministic fact extraction in express and standard (one model call fewer) | Implemented |
| Fast-model routing for reading tasks (`NGJ_LLM_MODEL_FAST`) | Implemented and tested; not exercised on a real second model |
| Adaptive debate rounds (stop when nothing is contested or challenges repeat) | Implemented; the real run used both rounds |
| No database transaction held across a model call | Implemented |
| Retrieval | BM25 in memory: about a millisecond per query. Optional semantic fusion: the public corpus (2,530 passages) was embedded once with local `nomic-embed-text` (about 25 minutes on this CPU, cached on disk, never recomputed for unchanged text). One paraphrased query took 0.3 s with BM25 alone and 0.8 s with fusion; fusion surfaced *Fateh Chand* where BM25 did not, and neither surfaced *Maula Bux* or section 74. That is one query, not a retrieval benchmark: retrieval quality is unmeasured. The cache is not committed (rebuild with `scripts/build_embeddings.py`) and semantic search is off unless `NGJ_EMBED_MODEL` is set, so every recorded proceeding used BM25 only |
| Incremental reassessment | What-if and reconsideration re-run only the judge or the reviewer, not the debate |
| Provider-specific: `reasoning_effort: none` for Ollama thinking models; larger context variant | Implemented after the first real call returned empty output and the second was silently truncated at 4,096 tokens |
| Compact contexts | Evidence is capped at 2,500 characters a document. Prompts still reach about 10,000 tokens by the judge stage; no summarisation step was built |

## Mock provider (plumbing only)

With the deterministic mock a comprehensive proceeding completes in under a second (21 calls). That measures the non-model overhead and nothing else.
