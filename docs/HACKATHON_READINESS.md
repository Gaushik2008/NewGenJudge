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
