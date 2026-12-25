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
