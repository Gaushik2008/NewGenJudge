# Real-model proceedings: what actually ran

Written by `scripts/real_run_report.py` from the recorded events, arguments and checkpoints of each run. No figure here is estimated and no failed step was replaced by mock output. "Not recorded" means the run was started before that counter existed.

## demo-real.final.db: trial proceeding `e2ffb908`

- Provider `openai_compatible:localhost:11434`, model `ngj-qwen3.5-4b-16k:latest`, mode `comprehensive`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 106.7 minutes; time inside model calls: 140.1 minutes
- Model calls: 20; tokens: 120754

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 7 | 43025 | 2779 | not recorded |
| AdvocateB | 6 | 33992 | 3507 | not recorded |
| CrossExaminer | 1 | 2134 | 309 | not recorded |
| Investigator | 1 | 1979 | 202 | not recorded |
| LegalResearcher | 1 | 1458 | 116 | not recorded |
| NeutralJudge | 1 | 9742 | 378 | not recorded |
| NeutralJudge (label-swap test) | 1 | 9857 | 391 | not recorded |
| ReviewJudge | 1 | 10403 | 402 | not recorded |
| StressTester | 1 | 8164 | 320 | not recorded |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 202 |
| issues | 116 |
| research | 0 |
| openings | 457 |
| cross_exam | 309 |
| debate | 2986 |
| reverse | 366 |
| closings | 471 |
| judge | 378 |
| stress | 321 |
| bias | 391 |
| review | 402 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | yes |
| Rebuttals stored | yes |
| Cross-examination questions generated | yes |
| ReverseTrial | yes |
| NeutralJudge assessment | yes |
| BiasGuard audit | yes |
| Independent review | yes |
| Final report with integrity hash | yes |

Arguments stored: A challenge 3, A opening 3, A rebuttal 6, B challenge 6, B opening 3, B rebuttal 3.
Arguments downgraded by checks: 6 of 30. Conceded in rebuttal: 0.
Debate: 2 round(s); ended because: round limit of 2 reached.

Validation problems logged (6): evidence basis without evidence → allegation: 5; authority not in the corpus: 1.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | insufficient_evidence | [] | 0 | none |
| I2 | insufficient_evidence | [] | 0 | none |
| I3 | legal_review_required | [] | 0 | none |

Label-swap test: inconsistent on ['I3'] of 3 compared.
Independent review outcome: modified.
ReverseTrial: escalated to the judge: yes; used only in reversal: {"B": {"evidence": [1, 2, 4], "statutes": [], "judgments": []}, "A": {"evidence": [4], "statutes": [], "judgments": []}}

Unresolved, as recorded: Whether the client's pre-delivery request for an unlisted feature created an enforceable obligation without written agreement.; Whether the missing discount-coupon feature prevents the condition precedent for payment from being met.; Whether the missing discount-coupon feature renders the site not 'working' per the contract's implied definition..

## ablation-real.db: trial proceeding `c76cf0fb`

- Provider `openai_compatible:localhost:11434`, model `ngj-qwen3.5-4b-16k:latest`, mode `baseline`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 3.8 minutes; time inside model calls: 3.8 minutes
- Model calls: 2; tokens: 5728

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| LegalResearcher | 1 | 1778 | 78 | 0 |
| NeutralJudge | 1 | 3950 | 153 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 0 |
| issues | 78 |
| judge | 153 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | no |
| Advocate B executed | no |
| Independent retrieval for each advocate and for the judge | no |
| Opening arguments stored for both sides | no |
| Challenges stored | no |
| Rebuttals stored | no |
| Cross-examination questions generated | no |
| ReverseTrial | no |
| NeutralJudge assessment | yes |
| BiasGuard audit | no |
| Independent review | no |
| Final report with integrity hash | yes |

Arguments stored: .
Arguments downgraded by checks: 0 of 0. Conceded in rebuttal: 0.
Debate: 0 round(s); ended because: n/a.

Validation problems logged (0): none.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | insufficient_evidence | [] | 0 | none |
| I2 | legal_review_required | [] | 0 | none |
| I3 | legal_review_required | [] | 0 | none |

Unresolved, as recorded: none recorded.

## ablation-real.db: trial proceeding `97553f24`

- Provider `openai_compatible:localhost:11434`, model `ngj-qwen3.5-4b-16k:latest`, mode `express`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 9.6 minutes; time inside model calls: 12.1 minutes
- Model calls: 4; tokens: 14401

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 1 | 3933 | 153 | 0 |
| AdvocateB | 1 | 3873 | 304 | 0 |
| LegalResearcher | 1 | 1774 | 74 | 0 |
| NeutralJudge | 1 | 4821 | 196 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 0 |
| issues | 74 |
| research | 0 |
| openings | 304 |
| judge | 196 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | no |
| Rebuttals stored | no |
| Cross-examination questions generated | no |
| ReverseTrial | no |
| NeutralJudge assessment | yes |
| BiasGuard audit | no |
| Independent review | no |
| Final report with integrity hash | yes |

Arguments stored: A opening 3, B opening 3.
Arguments downgraded by checks: 2 of 6. Conceded in rebuttal: 0.
Debate: 0 round(s); ended because: n/a.

Validation problems logged (2): support check flag: 2.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | insufficient_evidence | [] | 0 | none |
| I2 | insufficient_evidence | [] | 0 | none |
| I3 | insufficient_evidence | [] | 0 | none |

Unresolved, as recorded: Whether the absence of the discount-coupon feature prevents the site from being considered a 'working site' under the contract.; Whether the discount-coupon feature was required under the original scope or constituted a valid change request.; Whether the non-payment constitutes a breach entitling the creditor to interest given the disputed performance status..

## demo-hosted2.db: trial proceeding `ee50e551`

- Provider `openai_compatible:integrate.api.nvidia.com`, model `nvidia/nemotron-3.5-super-vl-120b-a12b`, mode `express`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 4.6 minutes; time inside model calls: 4.6 minutes
- Model calls: 19; tokens: 47584

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 1 | 5015 | 19 | 0 |
| AdvocateB | 1 | 4610 | 17 | 0 |
| EvidenceReviewer | 4 | 13040 | 134 | 0 |
| EvidenceVerifier | 7 | 3752 | 17 | 0 |
| FactAttributionVerifier | 2 | 2258 | 3 | 0 |
| LegalResearcher | 1 | 8413 | 56 | 1 |
| NeutralJudge | 2 | 10190 | 25 | 0 |
| QueryExpander | 1 | 306 | 4 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 0 |
| issues | 56 |
| research | 21 |
| openings | 170 |
| judge | 28 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | no |
| Rebuttals stored | no |
| Cross-examination questions generated | no |
| ReverseTrial | no |
| NeutralJudge assessment | yes |
| BiasGuard audit | no |
| Independent review | no |
| Final report with integrity hash | yes |

Arguments stored: A opening 6, B opening 5.
Arguments downgraded by checks: 10 of 11. Conceded in rebuttal: 0.
Debate: 0 round(s); ended because: n/a.

Validation problems logged (14): support check flag: 11; cited evidence does not address the claim: 2; other: 1.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | legal_review_required | [1, 2, 3] | 0 | conflicting assessments: label 'both_partially_supported', element table 'a_better_supported', second assessment 'insufficient_evidence'; referred for review; support check: Relies on evidence the other side disputes: #3. |

Unresolved, as recorded: Limitation has not been computed for this claim; Whether B gave written notice within 7 days of the strike under Clause 11; Whether the Rs 12,500 per day sum is a genuine pre-estimate or a penalty under Section 74; Whether the strike actually prevented performance for the full delay period; Which party the record favours on this issue was assessed inconsistently..

## demo-hosted2.db: trial proceeding `ae1f58e4`

- Provider `openai_compatible:integrate.api.nvidia.com`, model `nvidia/nemotron-3.5-super-vl-120b-a12b`, mode `comprehensive`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 4.3 minutes; time inside model calls: 5.3 minutes
- Model calls: 34; tokens: 127578

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 9 | 41414 | 87 | 0 |
| AdvocateB | 8 | 37719 | 99 | 0 |
| CrossExaminer | 1 | 2190 | 3 | 0 |
| EvidenceVerifier | 8 | 4312 | 24 | 0 |
| FactAttributionVerifier | 1 | 997 | 1 | 0 |
| Investigator | 1 | 1839 | 7 | 0 |
| LegalResearcher | 1 | 1248 | 2 | 0 |
| NeutralJudge | 1 | 6116 | 6 | 0 |
| NeutralJudge (label-swap test) | 1 | 6494 | 10 | 0 |
| QueryExpander | 1 | 275 | 2 | 0 |
| ReviewJudge | 1 | 21009 | 69 | 1 |
| StressTester | 1 | 3965 | 8 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 7 |
| issues | 3 |
| research | 11 |
| openings | 24 |
| cross_exam | 3 |
| debate | 65 |
| reverse | 36 |
| closings | 10 |
| judge | 7 |
| stress | 8 |
| bias | 10 |
| review | 69 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | yes |
| Rebuttals stored | yes |
| Cross-examination questions generated | yes |
| ReverseTrial | yes |
| NeutralJudge assessment | yes |
| BiasGuard audit | yes |
| Independent review | yes |
| Final report with integrity hash | yes |

Arguments stored: A challenge 6, A opening 1, A rebuttal 5, B challenge 5, B opening 4, B rebuttal 6.
Arguments downgraded by checks: 27 of 37. Conceded in rebuttal: 5.
Debate: 2 round(s); ended because: round limit of 2 reached.

Validation problems logged (44): support check flag: 38; other: 4; cited evidence does not address the claim: 1; legal conclusion without authority → inference: 1.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | insufficient_evidence | [4, 6] | 0 | support check: Relies on evidence the other side disputes: #6. |

Label-swap test: inconsistent on no issues of 0 compared.
Independent review outcome: full_reassessment_required.
ReverseTrial: escalated to the judge: yes; used only in reversal: {"B": {"evidence": [], "statutes": ["contract-act-1872 s.56"], "judgments": ["sc-2020-insc-392"]}, "A": {"evidence": [], "statutes": ["contract-act-1872 s.56", "contract-act-1872 s.73"], "judgments": ["sc-2020-insc-392"]}}

Unresolved, as recorded: Evidence of the actual duration and impact of the port strike on shipments beyond the supplier's notice date.; Evidence of whether the supplier gave written notice of the strike within 7 days as required by Clause 11 of the Supply Agreement (id=4).; Evidence regarding whether the buyer suffered any actual loss due to the delay, as contested by Party B.; Whether Party B gave written notice within seven days of the strike-caused delay and when the notice period began to run.; Whether the strike actually caused the delivery delay and whether it continued beyond 30 April 2026..

## demo04-local.db: trial proceeding `6c7bf5ac`

- Provider `openai_compatible:localhost:11434`, model `ngj-qwen3.5-4b-16k:latest`, mode `express`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 30.4 minutes; time inside model calls: 47.2 minutes
- Model calls: 11; tokens: 32619

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 1 | 4193 | 316 | 0 |
| AdvocateB | 1 | 4063 | 628 | 0 |
| FactAttributionVerifier | 3 | 2732 | 140 | 0 |
| LegalResearcher | 1 | 1489 | 119 | 0 |
| NeutralJudge | 5 | 20142 | 1631 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 0 |
| issues | 119 |
| research | 19 |
| openings | 628 |
| judge | 1056 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | no |
| Rebuttals stored | no |
| Cross-examination questions generated | no |
| ReverseTrial | no |
| NeutralJudge assessment | yes |
| BiasGuard audit | no |
| Independent review | no |
| Final report with integrity hash | yes |

Arguments stored: A opening 3, B opening 3.
Arguments downgraded by checks: 5 of 6. Conceded in rebuttal: 0.
Debate: 0 round(s); ended because: n/a.

Validation problems logged (9): support check flag: 8; judgment page reference dropped: 1.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | legal_review_required | [2, 3] | 0 | conflicting assessments: label 'both_partially_supported', element table 'a_better_supported', second assessment 'insufficient_evidence'; referred for review; support check: Relies on evidence the other side disputes: #3. |
| I2 | insufficient_evidence | [1, 3] | 0 | element not treated as established (it rests on a disputed document): The Supplier must show that it provided written notice of the strike within 7 da; finding withdrawn to match the element table: the label given was 'both_partially_supported', the table shows 'insufficient_evidence' (The burden is not discharged: not established: The Supplier must show that a port strike occurred between 2026-04-22 and 2026-05-12.; The Supplier must show that it provided written notice of the strike within 7 days of becoming aware of it.); support check: Relies on evidence the other side disputes: #3. |
| I3 | legal_review_required | [1] | 0 | conflicting assessments: label 'both_partially_supported', element table 'a_better_supported', second assessment 'legal_review_required'; referred for review |

Unresolved, as recorded: Which party the record favours on this issue was assessed inconsistently..

## demo-final.db: trial proceeding `bd7dc4fb`

- Provider `openai_compatible:integrate.api.nvidia.com`, model `nvidia/nemotron-3.5-super-vl-120b-a12b`, mode `standard`
- Final status: **completed** at stage `report`
- Wall time from first to last event: 6.7 minutes; time inside model calls: 7.5 minutes
- Model calls: 29; tokens: 73219

| Agent | Calls | Tokens | Seconds | Schema repairs |
|---|---:|---:|---:|---:|
| AdvocateA | 3 | 18841 | 59 | 0 |
| AdvocateB | 3 | 19182 | 76 | 0 |
| EvidenceReviewer | 5 | 17768 | 256 | 0 |
| EvidenceVerifier | 14 | 7786 | 37 | 0 |
| FactAttributionVerifier | 1 | 1058 | 4 | 0 |
| LegalResearcher | 1 | 1265 | 2 | 0 |
| NeutralJudge | 1 | 6938 | 13 | 0 |
| QueryExpander | 1 | 381 | 5 | 0 |

| Stage | Seconds |
|---|---:|
| intake | 0 |
| jurisdiction | 0 |
| facts | 0 |
| issues | 2 |
| research | 10 |
| openings | 118 |
| debate | 253 |
| judge | 17 |
| bias | 0 |
| report | 0 |

| Required element | In this run |
|---|---|
| Advocate A executed | yes |
| Advocate B executed | yes |
| Independent retrieval for each advocate and for the judge | yes |
| Opening arguments stored for both sides | yes |
| Challenges stored | yes |
| Rebuttals stored | yes |
| Cross-examination questions generated | no |
| ReverseTrial | no |
| NeutralJudge assessment | yes |
| BiasGuard audit | yes |
| Independent review | no |
| Final report with integrity hash | yes |

Arguments stored: A challenge 6, A opening 4, A rebuttal 4, B challenge 4, B opening 6, B rebuttal 6.
Arguments downgraded by checks: 26 of 30. Conceded in rebuttal: 2.
Debate: 1 round(s); ended because: round limit of 1 reached.

Validation problems logged (43): support check flag: 34; legal conclusion without authority → inference: 4; date not in the record: 2; other: 2; judgment page reference dropped: 1.

| Issue | Final state | Evidence cited | Authority cited | Safeguards applied |
|---|---|---|---|---|
| I1 | insufficient_evidence | [1, 2, 3] | 0 | the element table would show 'a_better_supported' but the assessment took no view; left as no view, for review; support check: Relies on evidence the other side disputes: #3.; support check: The claim draws a conclusion about intention, fault or waiver that the document does not state. |

Unresolved, as recorded: The amount recoverable, if any; The element table and the assessment disagree; a person should read both.; Whether B's notice of 10 May 2026 was within 7 days of the strike beginning on 22 April 2026; Whether Rs 12,500 per day is liquidated damages or a penalty under section 74 and whether proof of actual loss is required; Whether the strike actually existed and prevented shipment for the relevant period.
