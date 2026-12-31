# Hackathon readiness

Scored by the authors against the brief's own rubric, with the evidence for each score. **This is not 10/10 and is not claimed to be.** No lawyer and no independent reviewer has assessed the system.

## Score: 70 / 100

Recalculated on 26 December 2026 against the same rubric and weights, after the hosted-model benchmarks. The previous figure was also 70: one row went up and one went down, each on a measurement.

| Category | Weight | Score | Was | Evidence | What holds it back |
|---|---:|---:|---:|---|---|
| Indian constitutional and statutory intelligence | 12 | 8 | 8 | 22 Acts and 13 Articles with checksums; retrieval by legal issue, section number and courts' own citations; with search words from the hosted model, statute recall@10 on frozen queries 0.56 to 0.62 | Four in ten labelled provisions still outside the first ten; no earlier wording of any amended section; most headnote-named provisions are in Acts not in the corpus |
| Historical precedent intelligence | 13 | 8 | 8 | 619 judgments pinned by citation and PDF hash; citation graph in retrieval; judgment recall@10 on frozen queries 0.45 to 0.57 with hosted search words | Nothing officially verified; holdings are the reporter's words; treatment known for 14 judgments; models cited judgments without paragraph numbers in the recorded demonstration |
| Dual-agent adversarial innovation | 15 | 8 | 9 | Separate advocates, challenges tied to a named argument, rebuttals tied to the challenge; measured on 16 cases with a hosted model: adversarial express 4 of 11 decidable cases correct, comprehensive 4, single model with retrieval 2 | **Down one**: the measured advantage over a single model is two cases in one run each, which is not proof; no lawyer graded an argument; comprehensive costs 11 times the tokens of the single-model baseline |
| Evidence grounding and verification | 10 | 8 | 7 | **Up one**: fact attribution checked twice and a disagreement decides nothing; hybrid evidence verification scored 77 of 100 on a final set written by a separate annotator, with 1 of 65 unsupported claims accepted (rules alone: 36 of 100) | 95% target not met; 4 of 35 supported claims not passed; the annotators were models, not lawyers; without a hosted model only the rules run |
| Agentic orchestration | 10 | 8 | 8 | Durable stage runner; shared rate limit, bounded concurrency, retries, circuit breaker, cut-off answers re-asked; 96 hosted case-runs with no failed run | In-process execution; the machine restarted once more during local runs and the case in progress was lost |
| Advanced innovation modules | 10 | 7 | 7 | Unchanged | Unchanged: two replays run, 229 candidates unreviewed |
| Fairness, safety and abstention | 8 | 6 | 6 | No hosted run found for the wrong side in 96 case-runs; every configuration abstained on all 5 cases that call for it; an abstention is never turned into a finding | Unnecessary abstention on 4 to 10 of the 11 decidable cases depending on configuration; the final code decided 2 of 11 correctly (earlier code: 4 or 5); two "one side only" findings where both sides were supported; on the local model one case had a finding for each side |
| Security and privacy | 8 | 6 | 6 | Unchanged; hosted key held in the process environment only, gitleaks clean | Self-assessed only |
| UI/UX and accessibility | 5 | 4 | 4 | Unchanged | No screen-reader testing |
| Testing and reproducibility | 5 | 4 | 4 | Every real-model row tied to a commit, model and configuration; two blind claim sets; frozen retrieval queries | Blind sets were written by a model; one run per case; no independent human annotator |
| Deployment and documentation | 4 | 3 | 3 | Images built and the stack run and restarted in CI | Nothing deployed anywhere |

**26 December, after the reasoning sprint: still 70.** No row changes. What the sprint added is evidence, not capability on by default: passage-level citations now work in real proceedings (44 of 51 judgment citations resolved to a retrieved paragraph or page), which supports the existing precedent score but, with paragraph numbers available only in newer reports and no lawyer's check of applicability, does not raise it; four experimental changes to reduce unnecessary abstention helped on six development cases and made no difference on ten untouched cases (7 of 8 decidable cases without a view in both arms), so the fairness and dual-agent rows stay where they are; judge-first cost two to four times an express proceeding with no measured benefit.

The score is not higher because the two things the brief cares most about, a judge that decides clear cases and evidence verification at 95%, are both measured and both short of their targets.

## NewGenJudge 3.0 acceptance rubric (reported separately; not comparable with the score above)

Scored by the authors on 26 December 2026 against the owner's new rubric, on measurements only. The original-rubric score above stays at **70**: nothing that is on by default changed this round.

| Category | Points | Score | Evidence | What holds it back |
|---|---:|---:|---|---|
| Legal knowledge and applicability | 15 | 7 | 22 Acts and 13 Articles with checksums, commencement and amendment events; five versioned rule templates citing provisions verified to be in the corpus | Every rule is provisional and unreviewed; five templates cover a fraction of the twelve dispute categories; no earlier wording of amended sections; limitation not computed outside consumer complaints |
| Historical precedent intelligence | 10 | 5 | 619 judgments pinned by citation and hash; passage ids resolved by rule; 44 of 51 citations resolved to a paragraph or page | No ratio or obiter separation; treatment known for 14 judgments; applicability is a rule, not a legal judgement; older reports have no paragraph numbers |
| Evidence verification | 15 | 9 | Hybrid verifier 77 of 100 on a blind set, 1 of 65 unsupported claims accepted; symbolic statuses tied to words located in the record | Targets were 98% accuracy, 95% recall, 99% precision; labels by models, not lawyers; no confidence intervals worth stating at n=100 |
| Judicial reasoning | 20 | 6 | No wrong-side finding in any default-mode hosted run; every abstention case handled correctly; symbolic mode with judge review 2 of 8, rules alone 6 of 8 with one wrong-side | The default decides 1 of 8 decidable untouched cases; the only configuration that decides most cases is unreviewed and was wrong once |
| Adversarial intelligence | 10 | 2 | Dual advocacy works mechanically and its points are checked | No measured benefit over a single model or over rule evaluation; the argument graph was not built |
| Reliability and security | 10 | 7 | Access control, uploads, injection and audit tests; CI on SQLite, PostgreSQL, browser and Docker; per-case checkpoints; token limits | Self-assessed; machine restarts lost runs in progress; one restart unexplained |
| Performance | 5 | 3 | Symbolic mode 13 s and 3,900 tokens a case; Express 96 s; budgets enforced | Hosted only; the local fallback takes 15 to 30 minutes a case |
| UI/UX | 5 | 3 | Existing interface, 36 browser tests | Nothing of the new reasoning layer is shown in the interface; no screen-reader testing |
| Testing and evaluation | 5 | 3 | 555 tests; development and untouched sets kept apart; every row tied to a commit | No lawyer-reviewed labels; one run per case; untouched sets are small (10 cases) |
| Documentation and deployment | 5 | 4 | Full document set regenerated from scripts; Docker stack built and restarted in CI | Nothing deployed |
| **Total** | **100** | **49** | | |

**Update after the 3.1 non-inference round: 50.** One row moved: UI/UX 3 to 4, because the rule evaluation, burdens, passages, review requirements and argument standing are now shown in the interface (it builds; the new panel has no browser test). Nothing else moved, deliberately: the who-is-bound rule, the element-level review, the fact and argument graphs and the counterfactual suite are built and tested with scripted models only, and a score is not raised on code that has not been measured on a real model. The original-rubric score stays at 70.

**Update after the ninth round (hosted validation, 28 December): 59.** Measured changes only; the original-rubric score stays at **70**, because the three default modes are unchanged and the gain is in an experimental mode that rests on unreviewed rule templates.

| Category | Was | Now | Why |
|---|---:|---:|---|
| Legal knowledge and applicability | 7 | 8 | Eight templates; the who-is-bound rule measured on a real model (no wrong-side finding in the 80 symbolic judge-case runs of this round). Still every rule unreviewed |
| Historical precedent intelligence | 5 | 5 | Candidate authorities with paragraph and page for each template, but only two of the cited sections are named by any judgment held, and nothing separates ratio from obiter |
| Evidence verification | 9 | 10 | 89 of 100 on a fresh set, 1 of 65 unsupported claims accepted. Target 98%; labels by one model pass, unreviewed; the set may be easier |
| Judicial reasoning | 6 | 11 | Symbolic mode on fourteen untouched cases: 12 right, none wrong-side, 1 unnecessary abstention, against 4 of 12 for a single model and 2 of 6 for Express; four repeats identical; 12 of 12 counterfactual relationships. Held back: fourteen simple synthetic cases, expected answers unreviewed, experimental, unreviewed rules, eight kinds of claim only |
| Adversarial intelligence | 2 | 3 | Argument graph built and shown; advocacy on the rule table measured: it changed two of fourteen results, one each way. Still no measured net benefit |
| Reliability and security | 7 | 7 | Unchanged |
| Performance | 3 | 3 | Symbolic 29 s and 6,100 tokens a case; Express 212 s and 44,000 on the same cases. Hosted only |
| UI/UX | 4 | 4 | New panels and the experimental mode are browser-tested at three widths. No screen-reader testing |
| Testing and evaluation | 3 | 4 | Untouched set run once with code frozen, repeats, counterfactuals, a fresh evidence set. Still no lawyer-reviewed label and small sets |
| Documentation and deployment | 4 | 4 | Unchanged |
| **Total** | **50** | **59** | |

Both blockers below are still present, so this is not 100 and is not claimed to be.

**Update after the tenth round (28 December): 58.** Judicial reasoning goes down one, 11 to 10: a live run of an already-run case found for the wrong side (the rule evaluation took a former salesman's receipt as authority despite written notice to the contrary). The fault is fixed in rule library v5, but v5 has been run once, on that case, and the case gives different results on different runs. Nothing else moves. The adaptive controller, the wider counterfactual suite and the 100-case benchmark are built and not measured, so they add nothing; the second annotator supports the existing evidence score without raising it, because old and new verifiers have not been run on the same set. The original-rubric score stays at **70**.

**After stage 1 (eleventh round): still 58 and 70.** Rule library v5 on ten validation cases never run before: 7 right, no wrong-side finding, 2 unnecessary abstentions, 1 partly; the acceptance bar of 11 of 12 was not met. This is lower than the 12 of 14 on the earlier, simpler W cases, as expected of harder cases, and gives no ground for raising any row. The judicial-reasoning row was already lowered last round; it is not lowered again, because no wrong-side finding occurred and the misses are abstentions and a part result.

**Critical blockers under the new rubric (they override the number):**

| Blocker | Present? |
|---|---|
| Fabricated legal authorities | No |
| Unsupported decisive assessments | Not in default modes. Rule evaluation alone produced one wrong-side result; it is not output by any mode |
| Materially unreliable legal rules | **Yes, until reviewed**: all eight templates are unreviewed machine drafts |
| Cross-user data exposure | None found |
| Misrepresentation as an official court | No |
| Fabricated benchmark results | No |
| Missing professional validation for consequential legal use | **Yes** |

Two blockers are present, so the system is not at 100 and cannot be claimed to be, whatever the number.

**What is needed from outside to go further**
1. A qualified Indian lawyer to review the eight rule templates and the 52 expected answers in docs/LEGAL_REVIEW_PACKAGE.md. Without this the rule layer cannot leave "provisional".
2. (Done on 28 December: the owner accepted the exposure and 1,466,754 of 1,500,000 tokens were used. What follows was the request.) Approval of financial exposure for hosted inference. 1,500,000 tokens are authorised subject to verified pricing; pricing could not be verified for this account, so none has been used. Planned use on approval: who-is-bound regression and development cases in symbolic mode with the element-level review (about 60,000); the new untouched set once (about 90,000); repeat runs for variance (about 120,000); stable Express after the prompt fix (about 320,000); counterfactual variants (about 100,000); six-arm comparison (about 600,000).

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

1. A judge that decides the clear cases without loosening the safeguards: the hosted model's label and its own element table disagree too often. Then a graded evaluation by an Indian lawyer on 20–30 cases.
2. Corpus growth through the same pipeline: more Supreme Court reports are a manifest edit away; High Courts need a new source.
3. A lawyer-reviewed treatments file so overruled cases can be marked.
4. Running the Docker stack once.

Qualified Indian legal professional review remains necessary before any consequential real-world use.

## 5.0 deterministic-foundation update (31 December 2026): scores unchanged at 70 and 58

No hosted model was run in this round, so **both scores stay exactly 70/100 (original rubric) and 58/100 (new-architecture rubric)**. Per the scoring rule, deterministic code and scripted tests do not raise a row that is scored on measured model/legal outcomes.

What changed is the engineering foundation the rubric rows depend on, all verified locally:

- **Judicial reasoning (20):** the four recorded root causes now have deterministic guard rails — principal-source authority with the representative self-source rule and s.208 notice (W13), capacity-by-admission with the trading-name/owner distinction (F14), unique-match reference recovery (F03), and exact set-off/extent arithmetic (F16). The four cases replay to their expected directions under scripted fault injection; the wrong-side risk is reduced in the deterministic layer but **not re-measured on a model**.
- **Legal knowledge (15):** candidate rule library **v6** with full per-rule metadata (statutory basis with section titles, burdens, defences, exceptions, dependencies, provisional precedents, unresolved questions, review status) and a twelve-row authority decision table. v6 is an explicit **unvalidated candidate**; the measured v5 remains the active default. Rules remain unreviewed by any lawyer, so the critical blocker "materially unreliable legal rules pending review" and "missing professional validation" **remain**.
- **Evidence verification (15):** a stable-id reference resolver with validation, logged unique-match recovery and ambiguity refusal is added alongside the existing hybrid verifier; the 98% accuracy target and the old/new identical-set comparison are still unmet and still need hosted runs.
- **Testing (5):** 574 → **638 pytest tests** and **40 browser tests**, all green; ruff and the production web build clean. This strengthens the testing row's evidence but the row is scored on independent/lawyer-reviewed evaluation, which still does not exist, so the numeric score is not changed.
- **UI/UX (5):** a new courtroom panel shows identity posture, authority row, money arithmetic, extent/reference corrections and review flags at the three tested widths; the broader §25 list (issue tree, argument graph, precedent inspector polish, accessibility audit) is only partly addressed and no screen-reader audit was performed.

The two critical blockers named above are unchanged. The system is still not 10/100 and is not claimed to be.
