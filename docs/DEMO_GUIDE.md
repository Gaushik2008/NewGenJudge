# Demo guide

All scenarios in `benchmarks/demos/` are synthetic and labelled so. The replays use real reported judgments.

## Before the demo (5 minutes, once)

```bash
uv sync && uv run alembic upgrade head && uv run python scripts/load_legal_data.py
PYTHONPATH=packages:apps/api:apps/worker NGJ_LLM_PROVIDER=<provider> NGJ_LLM_MODEL=<model> uv run uvicorn ngj_api.main:app --port 8000
cd apps/web && pnpm install && pnpm dev          # http://localhost:5173
```

- **Live AI needs a fast provider.** Express mode makes four model calls. On a hosted OpenAI-compatible endpoint that is a few minutes; on this project's CPU-only laptop one call takes 2–15 minutes, so a live run there does not fit a 5-minute slot. See PERFORMANCE_REPORT.md for measured times.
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

If the live run is still going at 2:00, switch to the recorded comprehensive proceeding for the argument and bench steps, and say so.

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
- `04-commercial-supply` has **no real-model recording**: only a MOCK run, which carries a MOCK RUN notice and shows plumbing, not reasoning. Do not present it as inference.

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
