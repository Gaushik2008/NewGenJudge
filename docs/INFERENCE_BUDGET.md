# Inference budget: what was used and what is proposed

**Nothing below the first section has been approved.** No hosted call will be made beyond the remaining authorisation without the owner's explicit approval. Pricing for this NVIDIA account has never been verified: no charge or billing message was seen, which is not evidence that the endpoint is free. A token cap is not a spending cap.

## Used so far

| Authorisation | Used | Left |
|---|---:|---:|
| 1,500,000 tokens (28 December 2026, pricing unverified) | 1,496,614 | 3,386 |

Ninth round 1,466,754 (docs/BENCHMARK_REPORT.md). Tenth round 29,860: the two-case adaptive pilot (22,192) and one re-run of the failing case on rule library v5 (7,668).

## Proposed stages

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
