# Demo guide

All scenarios are synthetic and labelled so in their files (`benchmarks/demos/`), except the replay, which uses a real reported judgment.

```bash
uv run python scripts/demo.py 01-freelance-payment      # prints a summary, writes the report to benchmarks/demo_runs/
```

| # | Brief's demo | How to show it | Status |
|---|---|---|---|
| 1 | Freelance payment dispute | `scripts/demo.py 01-freelance-payment` or build it in the UI | Runs (mock and one real-model run) |
| 2 | Consumer refund | `scripts/demo.py 02-consumer-refund` (limitation is computed from s. 69 of the 2019 Act) | Runs with mock |
| 3 | Rental deposit | `scripts/demo.py 03-rental-deposit` (deposit calculation; Tamil Nadu tenancy law is flagged as missing) | Runs with mock |
| 4 | Commercial contract | `scripts/demo.py 04-commercial-supply` (Commercial Court pointer, s. 12A flag) | Runs with mock |
| 5 | Historical replay | `scripts/demo.py --replay maula-bux-1969`, or Historical Replay in the UI | Runs with mock |
| 6 | Fabricated precedent attack | `uv run pytest tests/integration/test_proceedings.py -k fabricated -q`; in the UI, Legal Library → Check citations with `Section 12 of the Digital Contracts Enforcement Act, 2021 and [2031] 4 SCR 1` | Test passes |
| 7 | ReverseTrial | Part of every proceeding; see the Bench column and report section 13 | Runs |
| 8 | Insufficient evidence | `scripts/demo.py 08-insufficient-evidence` → every finding "Insufficient evidence" | Runs with mock |

## A ten-minute walkthrough

1. Register two users in two browser profiles. User 1 creates a case; try a criminal description first to see the refusal.
2. Invite user 2 as Party B with the one-time token. Both give consent and add statements; upload a document each; admit or dispute the other's document.
3. Start a proceeding. Watch the Courtroom fill. Click any citation to open the source in the inspector.
4. Answer a cross-examination question as the party it was put to (the other party cannot answer it).
5. Open the report; export PDF; verify its integrity hash.
6. Run a what-if excluding a document; request reconsideration; propose a settlement and approve it from both sides.
7. Legal Library: open section 73 of the Contract Act; open *Kailash Nath* and follow its citation to *Fateh Chand*; compare two decisions by bench strength; set the timeline to 2016.
8. Historical Replay: run *Maula Bux*, then reveal the comparison and read the limitations aloud.

With the mock provider (the default) the text is extractive and labelled MOCK; the mechanics are real. With a real model, expect minutes per proceeding on a CPU.
