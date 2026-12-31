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

## The W13 wrong-side result: how authority is handled, and where it is not (28 December 2026)

Case W13: a retailer paid an advance in cash to a former salesman eighteen days after the wholesaler's written notice that he had left and could not collect money. Rule library v4 found for the retailer on one run in six. The fault was in the rule, not in a reader alone: a reader may misread, and the rule let that misreading decide.

What rule library v5 (the version measured in stage 1) distinguishes, and what it does not. Every line is the authors' reading of the Contract Act as held in the corpus; no lawyer has reviewed it.

| Question | How v5 handles it | Gap |
|---|---|---|
| Actual authority | P3: the person who dealt had the respondent's authority | The condition does not say whose document must show it. A reader took the representative's own receipt as showing authority. The record check verifies that quoted words are in the record, not who wrote them. **Not fixed in v5.** A corrected wording is drafted, unloaded and unrun, in `legal_data/rules/drafts/` |
| Apparent authority (holding out) | Folded into P3 ("the respondent's own words or conduct led the claimant to believe so") | Not separated from actual authority; holding out on disputed conduct (section 237) is listed as not decided |
| Terminated authority | Not a condition of its own | Termination matters only through notice (next line) |
| Notice of termination | N2: an admitted document shows the claimant had been told. In v5 an established N2 defeats P3 | If no other P condition stands, the table takes **no view** when P3 was also read as established (the documents pull both ways), and gives the respondent the better position when no P condition is established at all. Actual authority continuing despite the notice, and ratification, are listed as not decided |
| Personal undertaking | P2 (guarantee, express personal liability, undisclosed agency); not defeated by N1 or N2. A guarantee that is only disputed leaves the question open | The presumptions of section 230 are not evaluated |
| Principal and agent generally | P1 (own name), N1 (an admitted document names another and the respondent acted only for them); N1 defeats P1 | Partnership, lifting the corporate veil and the pretended agent's own liability (section 235) are not decided |
| Contradictory evidence on who is bound | A P condition and the N that answers it both established: no view, both named as blocking | Only the pairs P1/N1 and P3/N2 are modelled |
| Is an established answer dispositive? | No answer decides by itself. N1 or N2 gives the respondent the better position only where the claimant has established no way in which the respondent is bound; exceptions the template does not decide are always listed as unresolved on the finding | Whether "respondent better supported" or "no view" is right in that position is put to the reviewer |

Stage 1 showed the opposite failure of the same rule: in F14 nobody disputed who the seller was, and the table still took no view because no document tied the respondent to the shop's name. The who-is-bound rule is too weak against a misread receipt and too strict where capacity is not in issue. Both need a lawyer's decision before the rule is changed again; neither was changed during or after the stage 1 run.

## Resolution engineering in the 5.0 deterministic round (30–31 December 2026)

The four mechanisms were fixed in **code and rule text**, not by editing the benchmark cases, and are locked by deterministic tests (`tests/unit/test_identity.py`, `test_authority.py`, `test_evidence_refs.py`, `test_remedy_ledger.py`, `test_deterministic_layer.py`). The legal readings remain provisional and unreviewed; this is not the lawyer decision the audit asked for.

| Failure | Root-cause fix | Where |
|---|---|---|
| W13 authority from the representative's own receipt | Authority must originate with the **principal**; the representative's own receipt/assertion is a self-source and cannot establish authority. A pre-dealing written notice the third party acknowledged makes termination effective against that third party under **s.208** and negates reliance on holding out (**s.237**); the authority engine selects `AUTH-06`, downgrades P3 and marks a payment-to-agent element non-binding. Ratification (ss.196-197) and a fresh grant remain the only later cures. | `packages/ngj/authority/`, `legal_data/rules/authority-decision-table-v1.json`, v6 P3/N2 |
| F14 capacity blocked though never disputed | The Identity Resolver binds the respondent to the counterparty role from the contract documents and the respondent's own conduct/merits defence; a new **P5** records "capacity not genuinely in issue / admitted for this proceeding". A bare trading name still does **not** prove its owner: the legal form and any owner's personal obligation stay separate and are flagged. | `packages/ngj/identity/`, v6 P5 |
| F03 passage attributed to the wrong document | The Evidence Reference Resolver assigns stable ids, validates the named document, and recovers a wrong document **only** on a unique verified match, logging it; ambiguous matches are never substituted. The sale-of-goods rejection defence (v6 D3, ss.41-43/55) and multi-line remedy ledger keep the accepted lot payable and the validly rejected lot excluded. | `packages/ngj/evidence_refs/`, v6 D3, `calculation_engine/ledger.py` |
| F16 set-off extent misread as part | Exact Decimal ledger sums the established permitted deductions and reconciles the model's whole/part label against the figures: Rs 45,000 + Rs 17,000 = Rs 62,000 against a Rs 60,000 deposit is **whole**, refund 0, and the Rs 2,000 excess is not awarded. | `calculation_engine/ledger.py`, deterministic extent check |

The deterministic layer (`packages/ngj/symbolic/deterministic.py`) applies these after the two readings, records every before/after correction with its source, and leaves genuinely disputed or ambiguous material for a person. The v5 library stays the active, measured default; v6 is a selectable candidate (`NGJ_RULE_LIBRARY=6`) pending the frozen hosted validation and lawyer review the brief requires. Nothing here changes the recorded stage-1 numbers.
