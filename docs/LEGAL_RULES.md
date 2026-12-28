# Legal rule templates

Written by `scripts/gen_legal_rules.py` from `legal_data/rules/`; do not edit by hand.

**Every template here is provisional.** They were drafted by the system's authors from the text of the cited provisions. No lawyer has reviewed any of them, and none is authoritative law. They are used only by the experimental symbolic mode, whose output is reviewed by an independent model and labelled as resting on an unreviewed template.

Statuses a condition can take: established, not established, disputed, unknown, inapplicable. A burden that is not discharged is never treated as evidence for the other side.

Earlier library versions are kept in `legal_data/rules/` for the runs made with them: version 4 (`civil-rules-v4.json`), version 3 (`civil-rules-v3.json`), version 2 (`civil-rules-v2.json`), version 1 (`civil-rules-v1.json`).

## NewGenJudge civil rule templates, version 5 (`civil-rules-v5.json`)

PROVISIONAL. Machine-drafted templates. None has been reviewed by a lawyer; none is authoritative law.

Changes: v5: each answer on who is bound names the P condition it answers (N1 answers P1, N2 answers P3). Measured on a live run: one reading found authority (P3) established from a receipt signed by the former salesman while N2 (the claimant had been told he had no authority) was also established, and v4 then found for the claimant: the first wrong-side result of this mode, on a case earlier runs had got right or abstained on. A P condition whose answer is also established no longer binds; if no other P is established the table gives no view. v4: the who-is-bound rule gains P4, the respondent's own admission that the dealing was its own. Seen on a recorded demonstration (consumer refund): the invoice named neither party, the seller's statement spoke of 'our technician' and 'we offered', nobody disputed who sold the machine, and v3 took no view because no document named the respondent. P4 is established only by the respondent's own words, never by the claimant's. v3: the who-is-bound rule gains two answers the respondent may show (N1, N2). Measured on the six capacity cases with the hosted model: readers found P1-P3 not established but did not flag them as shown false, so a claim against a person the admitted documents show acted only for a named company ended as 'not shown' instead of for the respondent. The answers ask the same thing as a positive condition that needs a quoted passage. v2: who is bound is a separate rule every other rule depends on (v1 found for the wrong party when an employee had ordered for his company); cause of action, procedural conditions and remedy eligibility and calculation are separate fields; two templates added (consumer, Tamil Nadu deposit)

### IN-CIV-PARTY-001 v4: Who is bound: own capacity, representative capacity, agency and guarantee

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: nothing.
- Provisions: contract-act-1872 s. 126, contract-act-1872 s. 128, contract-act-1872 s. 182, contract-act-1872 s. 186, contract-act-1872 s. 188, contract-act-1872 s. 226, contract-act-1872 s. 230, contract-act-1872 s. 233, contract-act-1872 s. 235, contract-act-1872 s. 237. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.

| Id | Condition | Burden |
|---|---|---|
| P1 | The respondent is a party to the agreement in the respondent's own name and capacity: the document names the respondent, not a company, firm, employer or other person, as the buyer, borrower, client, tenant, supplier or the like | claimant |
| P2 | The respondent, though dealing for another (a company, firm, employer or principal), personally took on the obligation: signed a personal guarantee, expressly agreed to be personally liable, or contracted without disclosing that he acted for another | claimant |
| P3 | The respondent is bound by what its agent or representative did: the person who dealt with the claimant had the respondent's authority to do so, or the respondent's own words or conduct led the claimant to believe so | claimant |
| P4 | The respondent's own statement or document treats the dealing with the claimant as the respondent's own (it speaks of itself as having sold, supplied, lent, let, employed, serviced or been paid) and does not say that the respondent acted for someone else | claimant |
| N1 | An admitted document names someone other than the respondent (a company, firm, employer or principal) as the buyer, borrower, customer or other party who owes the obligation, and shows the respondent dealt or signed only on that other person's behalf | respondent |
| N2 | An admitted document shows that, before the dealing relied on, the claimant had been told that the person the claimant dealt with had no authority to act for the respondent | respondent |

The claimant must show at least one of these. Section 230: an agent who contracts on behalf of a disclosed principal is not personally bound, absent a contract to that effect; the presumptions in that section (principal abroad, principal undisclosed, principal who cannot be sued) are for a lawyer and are not evaluated An employee or director who orders or signs 'for and on behalf of' a named company is not thereby personally liable, and is not thereby immune: P2 asks whether he personally undertook the obligation A person who dealt with a pretended or unauthorised agent has no claim against the supposed principal unless P3 is shown (sections 235, 237) N1 and N2 are the respondent's answers on who is bound. They decide the matter only when none of P1-P3 is established: a personal undertaking (P2) or authority (P3) that is established prevails over N1 P4 rests on admission: what a party says against itself counts. It is not established by the claimant's statement, nor where the respondent says it acted for a company, employer or principal An established N answers the P it names: a document naming another as the party answers P1; notice to the claimant that the representative had no authority answers P3 (authority by holding out cannot survive such notice; actual authority despite the notice is for a lawyer). P2 and P4 are not answered by either

Not formalised, always left unresolved: apparent authority on disputed conduct (section 237); liability of a pretended agent to the person misled (section 235); lifting the corporate veil; whether silence on who contracted amounts to admission under the rules of pleading (Order VIII Rule 5 CPC); actual authority continuing despite a notice of termination; ratification of an unauthorised act (sections 196 to 200).

### IN-CIV-DEBT-001 v2: Recovery of a sum due under an agreement (invoice, fee, price, loan)

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: invoice, unpaid, loan, lent, fee, fees, price, balance, payment due, outstanding, instalment, commission, salary, dues.

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent under which the respondent had to pay the claimant money | claimant |
| E2 | What had to happen for the sum claimed to fall due has happened (the money was lent, the goods delivered, the work done or accepted, the due date passed) | claimant |
| D1 | The respondent has already paid the sum claimed, or part of it (to the claimant or to a person the claimant authorised) | respondent |
| D2 | A condition the agreement attaches to payment has not been met, or the claimant has not done all it had to do | respondent |

Remedy eligibility: Payment of the sum shown to be due; interest only if the agreement or a statute provides for it (Interest Act, 1978: discretionary, not evaluated here). Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised, always left unresolved: whether interest should be awarded; limitation (the three-year periods of the Limitation Act, 1963 are not computed).

### IN-CIV-REFUND-001 v2: Return of money paid (refund, deposit, advance, booking amount)

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: refund, deposit, advance, booking, return of, money back, cancellation, cancelled, withdraw, security deposit.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant paid the sum to the respondent, or to a person whose receipt binds the respondent | claimant |
| E2 | A term of the agreement, or an event it provides for (cancellation, withdrawal within the time allowed, vacating, non-performance by the respondent), entitles the claimant to have the sum, or part of it, returned | claimant |
| D1 | The agreement allows the respondent to keep or deduct the sum, or part of it (unpaid rent, charges, forfeiture, a non-refundable part), and the facts for that deduction are shown | respondent |
| D2 | The respondent has already returned the sum, or part of it | respondent |

Remedy eligibility: Return of the sum less whatever the agreement allows to be kept. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised, always left unresolved: whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court); consumer-law unfair-term arguments.

### IN-CIV-SUPPLY-001 v2: Failure to deliver or perform, or defective goods or services

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 73, sale-of-goods-act-1930 s. 57, sale-of-goods-act-1930 s. 59. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: not delivered, non-delivery, lost, damaged, defective, defect, deficiency, repair, not working, missing, short, faulty, did not, never.

| Id | Condition | Burden |
|---|---|---|
| E1 | The respondent agreed to supply, carry, repair or do something for the claimant | claimant |
| E2 | The respondent did not do it, or what was supplied or done was defective, lost or short | claimant |
| E3 | The agreement or the documents fix what is payable or recoverable in that event, or show the amount of the loss | claimant |
| D1 | The respondent did deliver or perform as agreed | respondent |
| D2 | A term of the agreement excludes or limits the respondent's liability, and the facts it requires are shown | respondent |
| D3 | The failure was caused by the claimant, or the claimant did not meet a condition (payment, notice, instructions) | respondent |

Remedy eligibility: The amount the agreement fixes or the loss shown; assessment of unliquidated damages is for a court. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised, always left unresolved: quantum of unliquidated damages; fitness for purpose and merchantable quality (Sale of Goods Act, section 16).

### IN-CIV-DELAY-001 v2: Agreed damages for delay or breach

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 74, contract-act-1872 s. 55, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: delay, late, liquidated, per day, penalty, agreed damages, time of the essence.

| Id | Condition | Burden |
|---|---|---|
| E1 | The agreement fixed a date or time for performance by the respondent | claimant |
| E2 | The respondent performed late, or not at all | claimant |
| E3 | The agreement names a sum payable for that breach, and the sum claimed follows from it by arithmetic | claimant |
| D1 | A term of the agreement excuses the delay, and every condition of that term (such as notice within a stated time) is shown to have been met | respondent |
| D2 | The claimant caused the delay or agreed to a later date | respondent |

Remedy eligibility: Reasonable compensation not exceeding the sum named (section 74). Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised, always left unresolved: whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review.

### IN-CIV-CONTRACT-000 v2: Claim under an agreement (general)

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: nothing more specific (general template).

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent themselves | claimant |
| E2 | The respondent did not do what that agreement required | claimant |
| E3 | The agreement or the documents show what the claimant is entitled to as a result | claimant |
| D1 | The respondent did what the agreement required, in whole or in part | respondent |
| D2 | The claimant did not meet a condition of the agreement, or the agreement allows what the respondent did | respondent |

Remedy eligibility: What the agreement provides; otherwise compensation under section 73, which is for a court to assess. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised, always left unresolved: quantum of damages; specific performance (discretionary under the Specific Relief Act, 1963).

### IN-CIV-CONSUMER-001 v1: Consumer complaint: defective goods, deficient service, or a refund the seller's terms allow

- Jurisdiction: India. Effective from: 2020-07-20. Depends on: IN-CIV-PARTY-001.
- Provisions: consumer-protection-act-2019 s. 2, consumer-protection-act-2019 s. 35, consumer-protection-act-2019 s. 39, consumer-protection-act-2019 s. 69. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: consumer, refund policy, warranty, defective, online order, purchased, customer, return policy, replacement.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant bought goods or hired a service from the respondent for a price | claimant |
| E2 | The goods were defective, the service was deficient, or an event happened for which the respondent's own terms promise a refund, replacement or repair | claimant |
| D1 | The respondent's terms exclude the remedy claimed in this situation (used or opened goods, time limit passed, damage caused by the buyer), and the facts for that exclusion are shown | respondent |
| D2 | The respondent has already refunded, replaced or repaired, in whole or in part | respondent |

Remedy eligibility: What the respondent's terms promise, or one of the reliefs in section 39 (for a Commission to choose). Remedy calculation: The price or part of it the documents show; compensation is not computed.

Procedural conditions (not evaluated): Section 69: a complaint must be filed within two years of the cause of action; computed separately by the jurisdiction engine from the date the party states

Not formalised, always left unresolved: whether a term is an unfair contract term; compensation for harassment or mental agony; which relief under section 39 is appropriate.

### IN-CIV-DEPOSIT-TN-001 v1: Refund of a tenancy security deposit (Tamil Nadu)

- Jurisdiction: Tamil Nadu. Effective from: 2019-02-22. Depends on: IN-CIV-PARTY-001.
- Provisions: tn-tenancy-act-2017 s. 11, contract-act-1872 s. 73. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json); the Tamil Nadu Act is a PRS-prepared copy hosted on India Code.
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: security deposit, tenant, landlord, vacated, rental agreement, lease; only in Tamil Nadu.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant paid a security deposit to the respondent landlord under the tenancy | claimant |
| E2 | The claimant has vacated and handed back the premises | claimant |
| D1 | The tenancy agreement or the law allows the landlord to deduct sums from the deposit (rent arrears, damage beyond normal wear), and the facts and amount of the deduction are shown | respondent |
| D2 | The landlord has already refunded the deposit, in whole or in part | respondent |

Remedy eligibility: Refund of the deposit after due deduction (section 11). Remedy calculation: Deposit less the deductions shown; no interest is computed.

Procedural conditions (not evaluated): The commencement date of the Tamil Nadu Act of 2017 and its application to a tenancy made earlier must be checked by a lawyer; the text held is a PRS-prepared copy

Not formalised, always left unresolved: what is normal wear and tear; whether the tenancy is registered as the Act requires and the effect if it is not.
