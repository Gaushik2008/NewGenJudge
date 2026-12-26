# Root-cause audit (26 December 2026)

What actually makes the system fail, traced from stored runs (`benchmarks/results/abstention_causes.json`, the run databases kept in the benchmark checkout) and from reading model output. Every statement here points to a measurement; nothing is inferred from design alone.

## Symptoms

| Symptom | Measurement |
|---|---|
| Decidable cases left without a view | 7 of 8 untouched cases (stable Express and the "fixed" Express alike); 4 to 10 of 11 on the earlier sixteen |
| Wrong-side findings | 0 in every hosted run |
| Evidence classification | 77 of 100 on the final blind set; 1 of 65 unsupported claims accepted |
| Retrieval recall@10, frozen queries | statutes 0.62, judgments 0.57 |
| Adversarial benefit | 4 of 11 against 2 of 11 for a single model, one run each: not established |

## Failure dependency graph

```
intake -> parsing -> fact extraction -> attribution -> issue framing -> retrieval -> ELEMENT CONSTRUCTION -> evidence check -> advocacy -> JUDGE LABEL -> safeguards -> result
                                              |                                          |                                         |             |
                                              |                                          v                                         v             v
                                              |                              (R1) free-form elements                  (R3) label contradicts   abstention
                                              |                              (R2) burden on wrong party                    own table         (correctly never
                                              v                                          |                            (R4) admitted documents   converted by rule)
                                 (R5) verifier asked a different                         |                                 treated as unproven
                                      question from the assessor  -----------------------+----> "disagreement" -> element not counted -> abstention
```

Retrieval, parsing and intake are **not** on any path to an abstention in the stored runs: no finding without a side was attributable to missing law or missing documents.

## Root causes, with the evidence for each

| | Root cause | Evidence | Status |
|---|---|---|---|
| R1 | The judge invents its own elements: up to eight an issue, including legal conclusions ("is entitled to relief"), the relief sought, and negatives no document can show ("the sum remains unpaid") | Development tables (run database `s2-E.db`): 5 of 8 elements on one issue were conclusions or relief, all "not shown" | Addressed in symbolic mode: conditions are fixed by a rule template |
| R2 | Burdens placed on the wrong party: the claimant asked to prove non-payment, a defence listed as the claimant's element (the J2 failure) | J2 as first run; "required element listed with no fact offered" is the largest remaining cause on the untouched runs | Addressed in symbolic mode: payment, conditions and exclusions are the respondent's to show |
| R3 | The judge's label contradicts its own table or its own reasoning ("B has established its answer in whole ... therefore both partly supported") | 18 "both" labels against one-sided tables in four stored configurations; again in symbolic development runs | Not solved. Detected and sent to review; a reasoning judge is being measured |
| R4 | The judge refuses admitted documents: "the only evidence is the untrusted loan agreement itself", "the agreement states the transfer but does not itself prove it occurred" | Symbolic development runs, judge reasoning recorded in `s3-symbolic.db` | Partly addressed: the prompt-injection warning said evidence was "untrusted" and now says it concerns instructions only. The scepticism persisted after the rewording, so the wording was a contributor, not the whole cause |
| R5 | The attribution verifier answered an issue-level question while the assessor worked element by element | 97 "disagreements" by construction in four configurations | Fixed as an option (element-level attribution); on its own it did not change untouched verdicts because R1 to R4 remained |
| R6 | Rules cannot follow a paraphrase | 38 and 36 of 100 by rule alone | Addressed by the hybrid verifier (77 of 100) |

## What the previous experiments showed, so they are not repeated

- Judge-first: no benefit at two to four times the cost. The final assessment decided fewer issues than the preliminary one in both pilots: more argument made the label less consistent (R3), not more.
- "Fixed" Express (four options): helped on development, no difference on untouched cases. It removed R5 and reduced R1 but left the judge free to write its own table and label (R1 to R4).
- More debate, more reasoning effort everywhere, semantic retrieval, reranking, the smaller model as verifier: each measured, none adopted.

## What follows

The common factor in R1 to R4 is that structure and conclusion are both left to one free-form model call. The materially different hypothesis is to fix the structure in advance (rule templates with burdens and defences), let a model do only what it is measurably good at (reading a document against one stated condition: 24 of 24 paraphrases recognised), apply burdens by rule, and keep an independent judge as a reviewer of specific conditions rather than the author of the whole assessment. That is the symbolic mode (`packages/ngj/symbolic/engine.py`); its measurements are in BENCHMARK_REPORT.md.

## Machine restarts

- 25 December, two restarts, and 26 December 03:09: the system log shows service watchdog timeouts and a device worker killed after minutes of unresponsiveness, with a local model at 7 GB or more and several other processes running. Consistent with memory exhaustion.
- 26 December 14:41: no local model was loaded and about 4 GB was free at the last check. The log for that boot ends with the thermal daemon "terminating on user request" and services being stopped in order, which is an orderly shutdown or reboot, not a crash and not memory exhaustion; the ACPI messages before it are firmware noise that also appears on normal boots. Who or what asked for the shutdown is not recorded. The machine was then off for two hours.
- For future runs `scripts/resource_watch.sh` logs available memory, load and every thermal zone every 30 seconds, flushed to disk, so a sudden stop can be told from an orderly one. At the time of writing the CPU zone read 81 C at a load of 21 with other work on the machine. No thermal or hardware protection was changed.
