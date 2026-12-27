# Demo guide

All scenarios in `benchmarks/demos/` are synthetic and labelled so. The replays use real reported judgments.

## Before the demo (5 minutes, once)

```bash
uv sync && uv run alembic upgrade head && uv run python scripts/load_legal_data.py
PYTHONPATH=packages:apps/api:apps/worker NGJ_LLM_PROVIDER=<provider> NGJ_LLM_MODEL=<model> uv run uvicorn ngj_api.main:app --port 8000
cd apps/web && pnpm install && pnpm dev          # http://localhost:5173
```

- **Live AI needs a fast provider.** Measured on the hosted NVIDIA models: an express proceeding takes about 1.5 minutes on the judge cases and 4.6 minutes on the demonstration case (the second evidence reader reasons and is the slow part). On this project's CPU-only laptop one call takes 2–15 minutes, so a live local run does not fit a 5-minute slot. See PERFORMANCE_REPORT.md.
- With a hosted provider every party must tick "external AI provider" consent or the run halts at intake. That is itself worth showing.
- **Fallback:** a recorded real-model proceeding is in `benchmarks/demo_runs/` (report, summary) and described in `docs/REAL_MODEL_RUN.md`. If you show it, say "this was recorded earlier with model X"; the report itself names the model and date. Never present it, or a MOCK run, as live inference. Mock runs carry a MOCK RUN notice on every screen and report.

Prepare two browser profiles signed in as two users, with the case, statements and documents of `01-freelance-payment` already entered (or run `uv run python scripts/demo.py 01-freelance-payment` to see the whole flow from the command line).

## The 3–5 minute demonstration

| Minute | Show | Say |
|---|---|---|
| 0:00 | Cases → New case. Paste "Bail application after an FIR for theft" | "Civil only. Criminal matters are refused by fixed rules before any model sees them." |
| 0:25 | Open the prepared freelance-payment case. Summary and Evidence tabs: two parties, consent, four documents with hashes, one disputed | "Two real parties. A hash proves a file is unchanged, not that it is true; the screen says so." |
| 0:50 | Proceedings → choose **Express**, read the "omits" list, start | "Three modes. The safeguards are the same in all three; only the depth changes, and the run says what it skipped." |
| 1:10 | Courtroom while it runs: stage list, live events | "Advocate A and Advocate B prepare separately, with separate retrieval. Neither sees confidential material; names are masked." |
| 2:00 | Advocate columns: an argument labelled "Allegation: no evidence cited" or "Downgraded by reference checks" | "It cited evidence that does not back the claim, so the system reclassified it as an allegation. That is the unsupported-claim rejection." |
| 2:40 | Click a statute citation, then a case citation | "Every citation opens the verified source: India Code text with its checksum, or the Supreme Court report page. An authority that is not in the corpus cannot be cited at all." |
| 3:20 | Bench: findings, "Safeguard applied", "References the system refused" | "The judge takes each issue separately and may take no view. Here is what the system refused, including any date a model wrote that is not in the documents." |
| 4:00 | Legal Library → Check citations: paste `Section 12 of the Digital Contracts Enforcement Act, 2021 and [2031] 4 SCR 1` | "Invented law is caught." |
| 4:30 | Export PDF, verify integrity | "Non-binding, hashed, and it lists its own limits." |

If the live run is still going at 2:00, switch to the recorded standard-mode proceeding for the argument and bench steps, and say so.

## Primary demonstration: the late delivery (`04-commercial-supply`)

One synthetic dispute that shows what a chatbot does not do. A retailer claims Rs 2,50,000 under a clause fixing Rs 12,500 for each day of delay; the supplier says a port strike excused the delay and that the sum is a penalty.

| What to show | Where | Why it matters |
|---|---|---|
| The obligation and the conflict | Summary and Evidence: clause 6 (time of the essence), clause 7 (Rs 12,500 a day), clause 11 (strikes excused **provided** written notice is given within 7 days), the supplier's notice dated 10 May for a strike that began on 22 April | Both parties rely on the same contract |
| Retrieval by legal issue | Courtroom, research panel: "liquidated damages, penalty", section 74 and section 73 of the Contract Act, *Fateh Chand*, *Maula Bux*, *Kailash Nath*, each with "matched on" | The words "penalty" and "delay" reach the law without naming a section |
| A meaningful challenge | Advocate A's challenge to B's strike point, tied to B's argument by its id | Challenges answer a named argument, not the case in general |
| An unsupported assertion corrected | B's point "the agreement excuses delay caused by strikes" marked **partially supported: the document states this subject to a condition that the claim leaves out** | The correction comes from a rule on the document's own words, not from a model's opinion |
| Arithmetic accepted, invention refused | A's Rs 2,50,000 (12,500 × 20 days) passes; any figure not derivable from the documents is flagged | Figures are checked, not trusted |
| A traceable assessment | Bench: the element table for each issue (who had to show what, established, contested or not shown, with document ids) and the finding that follows from it | The finding can be audited line by line; the judge may take no view |
| Invented law rejected | Legal Library → Check citations: `Section 12 of the Digital Contracts Enforcement Act, 2021 and [2031] 4 SCR 1` | Nothing outside the verified corpus can be cited |

Run it live with `uv run python scripts/demo.py 04-commercial-supply --mode express` (or `--mode standard`), or through the UI.

**Recorded fallbacks, and what each one is.** Say which you are showing; the report names the model and date.
- `benchmarks/demo_runs/01-freelance-payment.ngj-qwen3.5-4b-16k-latest.*`: a full comprehensive proceeding on the local model (recorded earlier, before the judge's element table existed).
- `benchmarks/demo_runs/replay-*.express.ngj-qwen3.5-4b-16k-latest.*`: the two historical replays on the local model, recorded 25 December 2026.
- `benchmarks/demo_runs/04-commercial-supply.standard.nvidia-nemotron-3.5-super-vl-120b-a12b.*`: **the final recorded demonstration (26 December 2026, release code).** Hosted NVIDIA model, standard mode, shipped settings: 401 s, 29 model calls, 73,219 tokens. Say "recorded earlier on a hosted model"; never show it as a live run. What it contains, checked against the report file:
  - Case registration, two parties, consent, documents with hashes and one disputed document.
  - Ten opening points, ten challenges each tied to a named argument (for example `A-chal-1-1` against `B-open-1`), ten rebuttals: 2 conceded, 3 accepted, 2 refuted, 3 partly refuted.
  - Section 74 of the Contract Act cited five times, sections 55 and 56 twice each. *Fateh Chand* cited four times through a retrieved passage id resolved to SCR page 526 (that 1963 report has no numbered paragraphs, so the passage is a page); a fifth citation of it without a passage is marked unresolved. Open the citation inspector on one of these.
  - Unsupported assertions rejected: 26 of 30 points downgraded, among them a date not in the record (struck), claims resting on the disputed notice, and points the evidence reading classed as insufficiently supported.
  - **No view taken.** The judge's element table shows Party A's two elements established and Party B's strike and notice elements not shown or contested, but the judge itself labelled the issue "insufficient evidence", and a rule never turns an abstention into a finding. Present it as a justified refusal to decide on an inconsistent assessment, and say that the system over-abstains (LEGAL_LIMITATIONS.md, 14a and 14d).
- `benchmarks/demo_runs/04-commercial-supply.nvidia-nemotron-3.5-super-vl-120b-a12b.*`: an earlier recording in comprehensive mode, made before passage-level citations existed. Hosted NVIDIA model, comprehensive mode, recorded 26 December 2026: 257 s, 34 model calls, 127,578 tokens. Say "recorded earlier on a hosted model"; never show it as a live run.
- `benchmarks/demo_runs/04-commercial-supply.express.nvidia-nemotron-3.5-super-vl-120b-a12b.*`: the same case in express mode on the hosted model: 277 s, 19 calls, 47,584 tokens. No debate rounds (express omits them).
- `benchmarks/demo_runs/04-commercial-supply.express.ngj-qwen3.5-4b-16k-latest.*`: the same case on the local model (offline fallback), recorded the same day: 30 minutes on CPU.
- `04-commercial-supply.mock-extractive-v1.*` is a MOCK run: it carries a MOCK RUN notice and shows plumbing, not reasoning. Do not present it as inference.

**What the comprehensive hosted recording shows, and what it does not.** Checked against the report file:
- Intake, fact reading, two independent advocates with separate retrieval, two debate rounds: 11 challenges each tied to a named argument (the first is A's challenge to B's strike point, `B-open-1`), 11 rebuttals, 5 points conceded, 3 refuted, 3 partly refuted; cross-examination questions, reverse trial, stress test, label-swap test and an independent review.
- Retrieval reached sections 73 and 74 of the Contract Act and *Fateh Chand*, *Maula Bux* and *Kailash Nath* from the words of the dispute; the advocates cited section 74 and *Fateh Chand* and *Kailash Nath*.
- Evidence verification read every point: none was accepted as directly supported, 20 were classed as insufficiently supported and 7 left for review; 19 of 27 arguments were downgraded. This is the checker being strict with argumentative points (it was validated on factual claims), and it is worth saying so.
- **The assessment took no view** (insufficient evidence), and the independent review asked for a full reassessment. In the express recording the issue was referred for review because the model's label ("both partly supported") and its own element table (Party A's elements established, Party B's notice within 7 days not shown) disagreed and a second assessment did not settle it. Present both as the system declining to decide, not as a finding for either party.
- **No passage-level citation in these two earlier recordings**: they predate passage ids. Use the final standard-mode recording above to show a resolved passage.

**Running it live on the hosted model** (four to five minutes once the corpus is loaded, in either mode; needs the key in the environment and external-AI consent, which the script gives for synthetic parties):

```bash
NGJ_LLM_PROVIDER=nvidia NVIDIA_API_KEY=... uv run python scripts/demo.py 04-commercial-supply            # comprehensive; add --mode express for the short form
```

## Symbolic mode (experimental; say so)

In the interface: Case → Proceedings → mode "symbolic (experimental)"; the form shows the warning that the rule templates are unreviewed. From the command line, with the hosted key in the environment (add `--options '{"advocacy": true}'` to let both advocates challenge the table):

```bash
NGJ_LLM_PROVIDER=nvidia NVIDIA_API_KEY=... uv run python scripts/demo.py 04-commercial-supply --mode symbolic --options '{}'
```

A rule template is chosen, a reader and an Element Review Judge each assess its conditions independently (who is bound, what the claimant must show, what the respondent may show), a condition they differ on is read again, and the result follows from the agreed conditions. The courtroom screen shows the table. The scenario `09-supply-representative` (an order placed by a company's purchase executive, one consignment accepted and one rejected) is written for this. This second version has not yet been run on a real model: the figures below are from the first version. Show the `symbolic` block of the finding in the JSON report. Say three things: the rule template is a provisional, unreviewed draft; in the first version a finding was given only where a free-form judge reached the same conclusion; on ten untouched cases that left 6 of 8 decidable cases undecided, and the rule evaluation on its own, which is not output, was right on 6 and wrong on 1. No recording of this mode on the demonstration case exists; do not present one.

### Recorded on the hosted model (28 December 2026)

Recordings, never to be presented as live: `benchmarks/demo_runs/<scenario>.symbolic.nvidia-…` (rule evaluation with both advocates' challenges and candidate authorities) and `<scenario>.express.nvidia-…` (advocates' openings, evidence support records, citations, independent assessment).

| Scenario | Symbolic with advocacy | Express |
|---|---|---|
| 01 unpaid freelance invoice | both partly supported (14,455 tokens, 44 s) | no view taken (50,682 tokens, 411 s; 4 references refused) |
| 02 consumer refund | Party A better supported (11,383 tokens, 33 s) | no view taken (39,889 tokens, 358 s; 6 references refused) |
| 09 supply through a company representative | both partly supported: authority shown, second consignment rejected (13,133 tokens, 41 s) | authority issue: Party A better supported; rejection issue: referred for review (61,860 tokens, 318 s) |

Say what each shows and does not: the symbolic results rest on unreviewed rule templates; Express took no view on two of the three.

## Historical replay demonstration (separate, 3 minutes)

1. Historical Replay → *Maula Bux* → Start. The packet shows Party A and Party B, no names, no court, no result.
2. Courtroom: point at the HISTORICAL REPLAY notice (law frozen before 19 August 1969, target hidden) and at the retrieved cases: only decisions that existed then, such as *Fateh Chand*.
3. Reveal: the Court's disposition (on the recorded local-model replay the system took no side on any of the three issues; say so), issue-by-issue comparison (same direction / opposite / we took no side), which provisions and authorities the Court used and whether the advocates found them, and the contamination controls.
4. Read the limitations aloud: a model may know the case; a match is not proof of correctness.

`uv run python scripts/demo.py --replay maula-bux-1969` does the same from the command line. A second packet, *Murlidhar Chiranjilal* (1961), has almost no earlier case law in the corpus, which shows the temporal cutoff biting.

## The eight demonstrations in the brief

| # | Demonstration | How | Status |
|---|---|---|---|
| 1 | Freelance payment | `scripts/demo.py 01-freelance-payment` or the UI | Runs; one full real-model run recorded |
| 2 | Consumer refund | `scripts/demo.py 02-consumer-refund` (limitation from s. 69 of the 2019 Act) | Runs (mock) |
| 3 | Rental deposit | `scripts/demo.py 03-rental-deposit` (Tamil Nadu tenancy law flagged as missing) | Runs (mock) |
| 4 | Commercial contract | `scripts/demo.py 04-commercial-supply` (retrieves s. 74, *Fateh Chand*, *Maula Bux*, *Kailash Nath*) | Runs (mock) |
| 5 | Historical replay | above | Runs (mock); 2 packets |
| 6 | Fabricated precedent attack | `uv run pytest tests/integration/test_proceedings.py -k "fabricated or fast_mode" -q`; UI: Check citations | Tests pass |
| 7 | ReverseTrial | part of every comprehensive proceeding; Bench column and report section 13 | Runs |
| 8 | Insufficient evidence | `scripts/demo.py 08-insufficient-evidence` → every finding "no view taken" | Runs (mock) |
