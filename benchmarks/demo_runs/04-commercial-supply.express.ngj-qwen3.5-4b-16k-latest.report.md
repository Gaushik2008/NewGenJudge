# NewGenJudge assessment report

> **AI-assisted, non-binding assessment. NewGenJudge is not a court, gives no legal advice and issues no orders. Have this reviewed by a qualified Indian legal professional before relying on it.**

> **OFFLINE LOCAL MODEL (ngj-qwen3.5-4b-16k:latest): a small model run on this machine as a fallback. It has not shown reliable legal reasoning in this project's evaluations.**

> **EXPRESS MODE: a shorter proceeding. Omitted: Model-based fact extraction (facts come from document stances and dates only); Cross-examination questions; Challenge and rebuttal rounds; ReverseTrial; Closings; Argument stress test; Label-swap bias test; Independent review.**

## 1. Case reference
- Case: Late delivery under a supplier agreement (`9f7e9ef47833431dba8c5c017dfb4a6d`)
- Proceeding: `6c7bf5acfe844813bd08f35e34da0322` (trial)
- Generated: 2026-12-26T05:05:51Z

## 2. Scope and jurisdiction
- Scope: supported_civil (contract). Recognised as a contract dispute.
- Possible forum: **Civil court**. Civil courts try all suits of a civil nature unless barred. (The Code of Civil Procedure, 1908 s.9, The Code of Civil Procedure, 1908 s.15, The Code of Civil Procedure, 1908 s.20) Check: Which court depends on the value of the claim and on where the defendant resides or the cause of action arose; value limits differ by State and change.
- Possible forum: **Commercial Court**. The dispute may be a 'commercial dispute' of specified value. (The Commercial Courts Act, 2015 s.2, The Commercial Courts Act, 2015 s.12A) Check: Depends on the definition of commercial dispute and the specified value in force. Pre-institution mediation may be mandatory where no urgent interim relief is sought.
- Possible forum: **Mediation**. Parties may agree to mediate at any stage. (The Mediation Act, 2023 s.5)
- Limitation: The period depends on the article of the Schedule to the Limitation Act that fits the claim: **not_computed**. The Schedule to the Limitation Act is not in the verified corpus, so no period is computed.

## 3. Party submissions
- **Party A** (allegation): The purchase order required delivery by 30 April 2026. The goods arrived on 20 May 2026. The agreement fixes Rs 12,500 a day for delay, so Rs 2,50,000 is due for 20 days. Relief sought: Payment of Rs 2,50,000.
- **Party B** (allegation): A port strike from 22 April to 12 May 2026 stopped all shipments. The agreement excuses delay caused by strikes. In any case the buyer has shown no loss, and the daily sum is a penalty. Relief sought: No payment, or only proved loss.

## 4. Chronology
- 2026-02-10: SUPPLY AGREEMENT dated 10/02/2026. Clause 6: Time of delivery is of the essence. Clause 7: For each day of delay (evidence #1)
- 2026-03-15: GOODS RECEIVED NOTE dated 20/05/2026 against purchase order dated 15/03/2026 requiring delivery by 30/04/2026. (evidence #2)
- 2026-04-22: ated 10/05/2026: shipment is held at the port owing to the strike that began on 22/04/2026. (evidence #3)
- 2026-04-30: dated 20/05/2026 against purchase order dated 15/03/2026 requiring delivery by 30/04/2026. (evidence #2)
- 2026-05-10: Letter from Supplier dated 10/05/2026: shipment is held at the port owing to the strike that began on 22/04/2026. (evidence #3)
- 2026-05-20: GOODS RECEIVED NOTE dated 20/05/2026 against purchase order dated 15/03/2026 requiring delivery by 30/04/2026. (evidence #2)
- Unclear date: evidence #1 writes '10/02/2026' (ambiguous day month)

## 5. Admitted facts
- Document 'Supply agreement' (agreement) was submitted by Party A. [evidence #1]
- Document 'Goods received note' (delivery_acknowledgement) was submitted by Party A. [evidence #2]

## 6. Disputed and alleged facts
- (disputed) Document 'Notice of delay' (notice) was submitted by Party B. [evidence #3]

## 7. Evidence inventory and limitations
| # | From | Title | Kind | Other side | SHA-256 |
|---|---|---|---|---|---|
| 1 | Party A | Supply agreement | agreement | admitted | `3a28e04003a91de1…` |
| 2 | Party A | Goods received note | delivery_acknowledgement | admitted | `ad6cc813cec021da…` |
| 3 | Party B | Notice of delay | notice | disputed | `9396c33d884e8581…` |
- A hash shows a file is unchanged since upload. It does not show the contents are true or admissible.

## 8. Legal issues
- **I1**: Did the Supplier fail to deliver the goods by the date specified in the Purchase Order?
- **I2**: Is the Supplier entitled to an exemption from liability for delay based on a port strike?
- **I3**: Is the claimed sum of Rs 2,50,000 recoverable as agreed damages or is it a penalty?

## 9. Law retrieved
Statute text is copied from India Code. Judgments are Supreme Court reports. Retrieval finds candidates; whether an authority truly governs this dispute needs a lawyer's review.

- The Indian Contract Act, 1872, s. 56: Agreement to do impossible act. (https://indiacode.gov.in/handle/123456789/531431)
- The Indian Contract Act, 1872, s. 73: Compensation for loss or damage caused by breach of contract. (https://indiacode.gov.in/handle/123456789/531447)
- The Indian Contract Act, 1872, s. 74: Compensation for breach of contract where penalty stipulated for. (https://indiacode.gov.in/handle/123456789/531448)
- The Interest Act, 1978, s. 3: Power of court to allow interest. (https://indiacode.gov.in/handle/123456789/526600)
- The Sale of Goods Act, 1930, s. 61: Interest by way of damages and special damages. (https://indiacode.gov.in/handle/123456789/524751)
- The Specific Relief Act, 1963, s. 20: Substituted performance of contract (https://indiacode.gov.in/handle/123456789/524842)
- The Specific Relief Act, 1963, s. 28: Rescission in certain circumstances of contracts for the sale or lease of immovable property, the specific performance of which has been decreed. (https://indiacode.gov.in/handle/123456789/524851)
- *FATEH CHAND v. BALKLSHAN DAS* 1964 1 SCR 515 (1963 INSC 1), bench of unknown strength: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Bench strength could not be read from the report; do not rank this against another Supreme Court decision without checking.
- *MAULA BUX v. UNION OF INDIA* 1970 1 SCR 928 (1969 INSC 189), bench of unknown strength: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Bench strength could not be read from the report; do not rank this against another Supreme Court decision without checking. Subsequent treatment unknown: no later judgment in this corpus discusses it. The report itself uses treatment language ('disapproved', SCR p. 928); that may refer to other cases.
- *M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.* 2015 1 SCR 627 (2015 INSC 22), bench of 2: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." 
- *M/S. EMAAR MGF LAND LIMITED v. AFTAB SINGH* 2018 14 SCR 791 (2018 INSC 1184), bench of 2: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Decided with reference to the Consumer Protection Act, 1986, since replaced (consumer-protection-act-2019). Whether the principle carries over needs review. The report itself uses treatment language ('overruled', SCR p. 823); that may refer to other cases.
- *PIONEER URBAN LAND & INFRASTRUCTURE LTD. v. GOVINDAN RAGHAVAN* 2019 5 SCR 1169 (2019 INSC 458), bench of 2: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Decided with reference to the Consumer Protection Act, 1986, since replaced (consumer-protection-act-2019). Whether the principle carries over needs review. Subsequent treatment unknown: no later judgment in this corpus discusses it.
- *DLF HOMES PANCHKULA PVT. LTD v. D.S. DHANDA, ETC. ETC.* 2019 7 SCR 1061 (2019 INSC 682), bench of 2: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Decided with reference to the Consumer Protection Act, 1986, since replaced (consumer-protection-act-2019). Whether the principle carries over needs review. Subsequent treatment unknown: no later judgment in this corpus discusses it.
- *PIONEER URBAN LAND AND INFRASTRUCTURE LIMITED & ANR. v. UNION OF INDIA & ORS.* 2019 10 SCR 381 (2019 INSC 889), bench of 3: **binding**. Law declared by the Supreme Court binds all courts in India (Constitution, Article 141). Only the ratio binds, not every observation. Article 141 reads: "The law declared by the Supreme Court shall be binding on all courts within the territory of India." Decided with reference to the Consumer Protection Act, 1986, since replaced (consumer-protection-act-2019). Whether the principle carries over needs review. Subsequent treatment unknown: no later judgment in this corpus discusses it. The report itself uses treatment language ('not a good law', SCR p. 405); that may refer to other cases.

## 10a. Advocate A
Position: Party A seeks payment of Rs 2,50,000 as agreed damages for the delay in delivery, arguing that the clause fixing a specific daily rate constitutes a genuine pre-estimate of loss rather than an unenforceable penalty.
Resolution sought: Award of Rs 2,50,000 to Party A based on the contractual stipulation for agreed damages.
- `A-open-1` opening, I1, basis allegation: The Supplier failed to deliver the goods by the date specified in the Purchase Order. [evidence #1, #2]
- `A-open-2` opening, I2, basis allegation: The Supplier is not entitled to an exemption from liability for delay based on a port strike. [evidence #1, #3]
- `A-open-3` opening, I3, basis allegation: The claimed sum of Rs 2,50,000 is recoverable as agreed damages and not a penalty. [evidence #1; law contract-act-1872 s.74; cases kailash-nath-2015 (SCR p.661), maula-bux-1969]

## 10b. Advocate B
Position: Party B opposes the claim for Rs 2,50,000 on three grounds: (1) The delay was excused by a port strike; (2) The notice of strike was timely given; and (3) The claimed sum is not recoverable as it exceeds reasonable compensation.
Resolution sought: Dismiss the claim for Rs 2,50,000 in full or reduce it to proven actual loss only.
- Own weakness acknowledged: The agreement states 'Time of delivery is of the essence' (Clause 6), which may limit the applicability of the strike exemption clause unless the notice requirement was strictly met.
- Own weakness acknowledged: Party B has not produced independent evidence verifying that a port strike actually occurred between 2026-04-22 and 2026-05-12; the notice letter is disputed by Party A.
- Own weakness acknowledged: The calculation of 20 days of delay (from 30 April to 20 May) may be contested if the exact start date of the strike or the duration of the hold-up is not precisely proven beyond the supplier's assertion.
- Own weakness acknowledged: Party B has not provided evidence of actual loss incurred by Party A, whereas Section 74 allows recovery even without proof of loss if the sum is a genuine pre-estimate of damages.
- `B-open-1` opening, I1, basis allegation: The Supplier did not deliver by the agreed date. [evidence #2]
- `B-open-2` opening, I2, basis allegation: The Supplier is exempt from liability due to a port strike. [evidence #1, #3]
- `B-open-3` opening, I3, basis allegation: The claimed sum of Rs 2,50,000 is not recoverable. [evidence #1; law contract-act-1872 s.74]

## 11. Cross-examination
- No questions were needed.

## 12. Debate
- Rounds: 0. Ended because: n/a.

## 13. ReverseTrial
- Not run in this proceeding.

## 14. Issue-by-issue assessment (version 1, NeutralJudge)
### I1: Qualified legal review required
Party A has established that the delivery date was 2026-04-30 and actual receipt was 2026-05-20 based on admitted evidence #2. Party B has not shown that the delay was excused by a port strike, as their notice #3 is disputed and no other document confirms the strike's impact or validity. [evidence #2, #3]
- Burden: not_discharged
- Unresolved: Which party the record favours on this issue was assessed inconsistently.
- Safeguard applied: conflicting assessments: label 'both_partially_supported', element table 'a_better_supported', second assessment 'insufficient_evidence'; referred for review
- Safeguard applied: support check: Relies on evidence the other side disputes: #3.
### I2: Insufficient evidence (no view taken)
Party B established both elements required for exemption: the existence of a strike clause in the agreement (evidence 1) and the provision of written notice within the statutory period (evidence 3). However, Party B failed to establish the factual element that a port strike actually occurred during the relevant window, as no document confirms the event itself. [evidence #1, #3]
- Burden: not_discharged
- Safeguard applied: element not treated as established (it rests on a disputed document): The Supplier must show that it provided written notice of the strike within 7 da
- Safeguard applied: finding withdrawn to match the element table: the label given was 'both_partially_supported', the table shows 'insufficient_evidence' (The burden is not discharged: not established: The Supplier must show that a port strike occurred between 2026-04-22 and 2026-05-12.; The Supplier must show that it provided written notice of the strike within 7 days of becoming aware of it.)
- Safeguard applied: support check: Relies on evidence the other side disputes: #3.
### I3: Qualified legal review required
Party A has established that the agreement fixes a specific daily rate of Rs 12,500 for delay under Clause 7 of the supply agreement (evidence id=1), which is admitted by the other side. Party B has not shown any fact to establish that this sum is unreasonable or constitutes a penalty. While Party B alleges the sum is a penalty and cites a strike as an excuse, no document establishes that the strike was valid or that the daily rate exceeds reasonable compensation. [evidence #1]
- Burden: not_discharged
- Unresolved: Which party the record favours on this issue was assessed inconsistently.
- Safeguard applied: conflicting assessments: label 'both_partially_supported', element table 'a_better_supported', second assessment 'legal_review_required'; referred for review

## 15. Calculations
- None requested.

## 16. Argument stress test
- Not run.

## 17. Independent review
- Not run.

## 18. Bias audit

## 19. Non-binding recommendation
On I1, no view is taken (legal review required): Which party the record favours on this issue was assessed inconsistently. On I2, no view is taken (insufficient evidence): the record does not decide it On I3, no view is taken (legal review required): Which party the record favours on this issue was assessed inconsistently. Before going further the parties could exchange the documents named as missing; nothing here favours either side. This is a non-binding, AI-assisted view for the parties' own use. It is not an order, and a qualified lawyer should review it before anyone relies on it.

## 20. Settlement
Settlement is voluntary. Proposals are recorded only when both parties approve them.

## 21. Remaining uncertainty
- Limitation has not been computed for this claim; have it checked before relying on the assessment.
- Which party the record favours on this issue was assessed inconsistently.

## 22. References the system refused
- AdvocateA: support check: Relies on evidence the other side disputes: #3.; support check: The document's sentence and the claim differ on a negative: one says it did not or is not, the other that it did or is.
- AdvocateA: support check: The document's sentence and the claim differ on a negative: one says it did not or is not, the other that it did or is.; maula-bux-1969: SCR page 929 does not appear to address the point; page reference dropped
- AdvocateB: support check: The cited document(s) share almost no distinctive words with the claim; they do not appear to address it.
- AdvocateB: support check: Relies on evidence the other side disputes: #3.; support check: The document's sentence and the claim differ on a negative: one says it did not or is not, the other that it did or is.
- AdvocateB: support check: States an amount that is not in any cited document: Rs 250000.; support check: The cited document(s) share almost no distinctive words with the claim; they do not appear to address it.

## 23. Reconsideration
Either party may ask for internal reconsideration on stated grounds (wrong facts, missed evidence, wrong law, unfairness, arithmetic, new evidence). It is not a judicial appeal.

## 24. Provenance
- Provider: openai_compatible:localhost:11434; model: ngj-qwen3.5-4b-16k:latest; mock: False; tokens: 32619
- Statute corpus lock: `b5078ea2d396d8f6282300b8c4f266a4634f86ed41264f330d83a59452cfbb9f`
- Judgment corpus lock: `e0a0ca35f4b08ec5b11d6a95f1ee3b6693596b8211749f4b9b14f45c8e66d92c`
- Jurisdiction rules: 2026-12-25.1
- Report integrity hash (SHA-256): `eb9bc3765b39b35cd259258e9eb71b4dcc251f0d898b4d63155bd02164b465a8`
