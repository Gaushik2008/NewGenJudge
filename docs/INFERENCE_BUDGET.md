# Inference budget: what was used and what is proposed

**Nothing below the first section has been approved.** No hosted call will be made beyond the remaining authorisation without the owner's explicit approval. Pricing for this NVIDIA account has never been verified: no charge or billing message was seen, which is not evidence that the endpoint is free. A token cap is not a spending cap.

## Used so far

| Authorisation | Used | Left |
|---|---:|---:|
| 1,500,000 tokens (28 December 2026, pricing unverified) | 1,496,614 | 3,386 |

Ninth round 1,466,754 (docs/BENCHMARK_REPORT.md). Tenth round 29,860: the two-case adaptive pilot (22,192) and one re-run of the failing case on rule library v5 (7,668).

## Stage 1 as run (approved: 75,000 tokens)

Rule library v5 frozen by hash, twelve validation cases designated beforehand, one run each. 68,591 tokens used; ten cases ran and two were not started because a further case could have passed the cap (the estimate of 6,100 tokens a case was too low for these cases: they averaged 6,859). Result: 7 of 10 right, no wrong-side finding, 2 unnecessary abstentions, 1 partly. **The acceptance bar (11 of 12) was not met.**

**Recommendation: do not approve stage 2 as written.** Stage 2 compares advocacy arms, and the stage 1 misses are not about advocacy: one is the who-is-bound rule blocking a case where capacity was not in issue, one a mis-quoted passage, one an arithmetic misreading of extent. Spending 450,000 tokens on advocacy before those are dealt with would measure the wrong thing. What would be worth approving instead, in this order:

1. A lawyer's decision on the two who-is-bound questions in docs/ROOT_CAUSE_AUDIT.md (no tokens).
2. Then a repeat of stage 1 on the twelve validation cases not yet run, with whatever rule version results, fixed beforehand (about 90,000 tokens at the measured cost, so that all twelve complete).

## Proposed stages (as first written; stage 2 onward not approved and not recommended in this form)

Each stage is run only if the one before it met its condition. Estimates use measured costs: symbolic 6,100 tokens a case, always-on advocacy 10,700, adaptive about 8,000 (it opens about two thirds of cases), single model 17,400, Express 44,000, evidence set 166,000 a pass.

| Stage | What | Cases | Estimated tokens | What it would show | Stop if |
|---|---|---|---:|---|---|
| 1 | Library v5 on the 24 validation cases, three runs each (symbolic, no advocacy) | 24 x 3 | 440,000 | Whether v5 holds on cases never run, with run-to-run variance, on harder cases than W | any wrong-side result: stop, find the cause, do not go on |
| 2 | Adaptive against always-on advocacy and against stage 1, same 24 cases, one run each | 24 x 2 | 450,000 | Whether adaptive advocacy helps, and what it costs, on matched cases | adaptive is not better than no advocacy on these cases: drop stage 4's advocacy arm |
| 3 | Old and new evidence verifier on the same two frozen sets (eighth and ninth) | 2 x 100 x 2, less the two passes already stored | 330,000 | Whether the verifier improved or the ninth set was easier | none; it is a measurement |
| 4 | Frozen test, once, the configuration chosen after stage 2, with single model and Express on the same 24 | 24 x 3 arms | 1,650,000 (Express is 1,060,000 of it) | The headline comparison on cases nobody has seen | run Express on 12 only if the budget is cut: then compare on those 12 only |
| 5 | Counterfactual suite, new variants, six cases | about 70 variants | 430,000 | Consistency under payment, disputed documents and irrelevant changes | more than one relationship fails in the first two cases |
| Total | | | about 3,300,000 | | |

Smallest useful step: stage 1 on 12 validation cases, one run each (about 75,000 tokens).

## What must not be done with a new budget

- The frozen test set is run once, on a configuration fixed in writing beforehand. No rule, prompt or trigger is changed after its results are read and then reported as tested.
- No stage is skipped to reach stage 4 sooner. A wrong-side result at any stage stops the plan.
- Results on unmatched case subsets are not compared.

## 5.0 deterministic round (30–31 December 2026): 0 hosted tokens

The identity, authority, evidence-reference and remedy engines, rule library v6, the deterministic layer, 64 new tests and the UI panel were all built and verified **without a single hosted model call**. The prior authorization remains effectively exhausted (3,386 tokens left of 1,500,000; the separate 75,000-token Stage 1 approval used 68,591). Nothing below is approved or spent.

## Proposed v6 replacement validation — recalculated from observed consumption (not approved)

Observed per-case means already in this file: symbolic W/capacity cases **6,107** tokens (ninth round); the harder Stage 1 F validation cases **6,859** tokens (68,591 / 10). v6 adds two conditions (P5, D3) to the reader/judge prompts but the deterministic layer adds **no model calls**, so a realistic per-case upper bound is about **8,000 tokens** (6,859 × ~1.15 plus margin); capacity repeats are bounded at **7,000**.

| Suite (per brief §21–22) | Cases/runs | Upper bound each | Estimate |
|---|---:|---:|---:|
| Previously unused validation cases, v6 frozen beforehand | 12 | 8,000 | 96,000 |
| W13 repeatability runs | 6 | 7,000 | 42,000 |
| Targeted regression runs (W13, F14, F03, F16) | 4 | 8,000 | 32,000 |
| Contingency (~15% of subtotal) | — | — | 26,000 |
| **Total proposed new authorization** | | | **≈ 196,000 tokens** |

The brief's 180,000 figure remains a plausible planning ceiling if per-case use stays near the observed 6,900; the table above deliberately uses upper bounds. Before any run: freeze code, `civil-rules-v6.json` by hash, model configuration and the exact case list; keep the 24 frozen test cases untouched; require ≥11 of 12 correct-or-justified-abstention, **zero wrong-side and zero unsupported decisive findings**, correct deterministic money and reference attribution; stop the budget if any wrong-side finding occurs. Report repeatability and the targeted regression separately. Token counts are not prices: pricing for this account has never been verified.

The machine-readable frozen validation configuration (rule-library hash, model configuration, the twelve previously-unused validation cases, W13 repeatability and targeted regressions, per-case token limits, acceptance and stop conditions, checkpoint/resume support, and the preserved frozen test cases) is in `benchmarks/validation_v6.json`. Nothing there is executed or approved.
