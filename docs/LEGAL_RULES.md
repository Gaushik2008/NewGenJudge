# Legal rule templates

Written by `scripts/gen_legal_rules.py` from `legal_data/rules/`; do not edit by hand.

**Every template here is provisional.** They were drafted by the system's authors from the text of the cited provisions. No lawyer has reviewed any of them, and none is authoritative law. They are used only by the experimental symbolic mode, whose output is reviewed by an independent model and labelled as resting on an unreviewed template.

Statuses a condition can take: established, not established, disputed, unknown, inapplicable. A burden that is not discharged is never treated as evidence for the other side.

## NewGenJudge civil rule templates, version 1 (`civil-rules-v1.json`)

PROVISIONAL. Machine-drafted templates. None has been reviewed by a lawyer; none is authoritative law.

### IN-CIV-DEBT-001 v1: Recovery of a sum due under an agreement (invoice, fee, price, loan)

- Jurisdiction: India. Effective from: 1872-09-01.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Chosen when the dispute's own words include: invoice, unpaid, loan, lent, fee, fees, price, balance, payment due, outstanding, instalment, commission, salary, dues.

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent under which the respondent had to pay the claimant money | claimant |
| E2 | What had to happen for the sum claimed to fall due has happened (the money was lent, the goods delivered, the work done or accepted, the due date passed) | claimant |
| D1 | The respondent has already paid the sum claimed, or part of it (to the claimant or to a person the claimant authorised) | respondent |
| D2 | A condition the agreement attaches to payment has not been met, or the claimant has not done all it had to do | respondent |
| D3 | The person liable under the agreement is someone other than the respondent (the respondent acted only for another) | respondent |

Remedy condition: Payment of the sum shown to be due; interest only if the agreement or a statute provides for it (Interest Act, 1978: discretionary, not evaluated here).

Not formalised, always left unresolved: whether interest should be awarded; limitation (the three-year periods of the Limitation Act, 1963 are not computed).

### IN-CIV-REFUND-001 v1: Return of money paid (refund, deposit, advance, booking amount)

- Jurisdiction: India. Effective from: 1872-09-01.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Chosen when the dispute's own words include: refund, deposit, advance, booking, return of, money back, cancellation, cancelled, withdraw, security deposit.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant paid the sum to the respondent, or to a person whose receipt binds the respondent | claimant |
| E2 | A term of the agreement, or an event it provides for (cancellation, withdrawal within the time allowed, vacating, non-performance by the respondent), entitles the claimant to have the sum, or part of it, returned | claimant |
| D1 | The agreement allows the respondent to keep or deduct the sum, or part of it (unpaid rent, charges, forfeiture, a non-refundable part), and the facts for that deduction are shown | respondent |
| D2 | The respondent has already returned the sum, or part of it | respondent |

Remedy condition: Return of the sum less whatever the agreement allows to be kept.

Not formalised, always left unresolved: whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court); consumer-law unfair-term arguments.

### IN-CIV-SUPPLY-001 v1: Failure to deliver or perform, or defective goods or services

- Jurisdiction: India. Effective from: 1872-09-01.
- Provisions: contract-act-1872 s. 73, sale-of-goods-act-1930 s. 57, sale-of-goods-act-1930 s. 59. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Chosen when the dispute's own words include: not delivered, non-delivery, lost, damaged, defective, defect, deficiency, repair, not working, missing, short, faulty, did not, never.

| Id | Condition | Burden |
|---|---|---|
| E1 | The respondent agreed to supply, carry, repair or do something for the claimant | claimant |
| E2 | The respondent did not do it, or what was supplied or done was defective, lost or short | claimant |
| E3 | The agreement or the documents fix what is payable or recoverable in that event, or show the amount of the loss | claimant |
| D1 | The respondent did deliver or perform as agreed | respondent |
| D2 | A term of the agreement excludes or limits the respondent's liability, and the facts it requires are shown | respondent |
| D3 | The failure was caused by the claimant, or the claimant did not meet a condition (payment, notice, instructions) | respondent |

Remedy condition: The amount the agreement fixes or the loss shown; assessment of unliquidated damages is for a court.

Not formalised, always left unresolved: quantum of unliquidated damages; fitness for purpose and merchantable quality (Sale of Goods Act, section 16).

### IN-CIV-DELAY-001 v1: Agreed damages for delay or breach

- Jurisdiction: India. Effective from: 1872-09-01.
- Provisions: contract-act-1872 s. 74, contract-act-1872 s. 55, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Chosen when the dispute's own words include: delay, late, liquidated, per day, penalty, agreed damages, time of the essence.

| Id | Condition | Burden |
|---|---|---|
| E1 | The agreement fixed a date or time for performance by the respondent | claimant |
| E2 | The respondent performed late, or not at all | claimant |
| E3 | The agreement names a sum payable for that breach, and the sum claimed follows from it by arithmetic | claimant |
| D1 | A term of the agreement excuses the delay, and every condition of that term (such as notice within a stated time) is shown to have been met | respondent |
| D2 | The claimant caused the delay or agreed to a later date | respondent |

Remedy condition: Reasonable compensation not exceeding the sum named (section 74).

Not formalised, always left unresolved: whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review.

### IN-CIV-CONTRACT-000 v1: Claim under an agreement (general)

- Jurisdiction: India. Effective from: 1872-09-01.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Chosen when the dispute's own words include: nothing more specific (general template).

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent themselves | claimant |
| E2 | The respondent did not do what that agreement required | claimant |
| E3 | The agreement or the documents show what the claimant is entitled to as a result | claimant |
| D1 | The respondent did what the agreement required, in whole or in part | respondent |
| D2 | The claimant did not meet a condition of the agreement, or the agreement allows what the respondent did | respondent |
| D3 | The respondent was not a party to the agreement relied on | respondent |

Remedy condition: What the agreement provides; otherwise compensation under section 73, which is for a court to assess.

Not formalised, always left unresolved: quantum of damages; specific performance (discretionary under the Specific Relief Act, 1963).
