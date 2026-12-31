# Legal rule templates

Written by `scripts/gen_legal_rules.py` from `legal_data/rules/`; do not edit by hand.

**Every template here is provisional.** They were drafted by the system's authors from the text of the cited provisions. No lawyer has reviewed any of them, and none is authoritative law. They are used only by the experimental symbolic mode, whose output is reviewed by an independent model and labelled as resting on an unreviewed template.

Statuses a condition can take: established, not established, disputed, unknown, inapplicable. A burden that is not discharged is never treated as evidence for the other side.

Earlier library versions are kept in `legal_data/rules/` for the runs made with them: version 5 (`civil-rules-v5.json`), version 4 (`civil-rules-v4.json`), version 3 (`civil-rules-v3.json`), version 2 (`civil-rules-v2.json`), version 1 (`civil-rules-v1.json`).

**Selection (legal_data/rules/library.json):** the active default is version **5**; the newest library below (version 6) is `candidate_unvalidated`. A candidate library is not promoted to a validated default by scripted tests; promotion needs the frozen hosted validation and lawyer review the 5.0 brief requires. Pin a version with `NGJ_RULE_LIBRARY` or `load_rules(version=...)`.

The agency/representative-capacity decision table is `legal_data/rules/authority-decision-table-v1.json` (twelve rows grounded in Contract Act ss.126-128, 182, 186-188, 196-200, 201-210, 226, 228, 230, 233, 235, 237); the deterministic engines are `ngj.identity`, `ngj.authority`, `ngj.evidence_refs` and `ngj.calculation_engine.ledger`.

## NewGenJudge civil rule templates, version 6 (`civil-rules-v6.json`)

PROVISIONAL. Machine-drafted v6 incorporating the identity, authority, evidence-reference and remedy corrections. No rule has been reviewed by a lawyer; none is authoritative law; scripted tests do not validate the law.

Changes: v6 foundational corrections: (1) P3 requires a PRINCIPAL source for authority and states the self-source rule; (2) new P5 treats counterparty identity as admitted where the respondent's own words/documents/conduct treat the dealing as its own and no identity denial is made, while keeping trading-name legal form separate; (3) N2 grounded in Contract Act s.208 with third-party knowledge/acknowledgment; (4) DEBT gains a sale-of-goods rejection defence (D3, ss.41-43/55) and consignment/inspection vocabulary so a price claim with a rejected lot is not forced onto the general template; (5) money rules carry arithmetic descriptors for the deterministic remedy engine (exact Decimal, set-off cap, multi-line claims, extent reconciliation); (6) every rule carries statutory_basis with section titles, burden_assignments, relevant_precedents, unresolved_legal_questions and review_status. The identity resolver (ngj.identity), authority engine (ngj.authority + authority-decision-table-v1.json), evidence reference resolver (ngj.evidence_refs) and remedy ledger (ngj.calculation_engine.ledger) implement the same corrections deterministically.

### IN-CIV-PARTY-001 v5: Who is bound: own capacity, representative capacity, agency and guarantee

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: nothing.
- Provisions: contract-act-1872 s. 126, contract-act-1872 s. 128, contract-act-1872 s. 182, contract-act-1872 s. 186, contract-act-1872 s. 188, contract-act-1872 s. 226, contract-act-1872 s. 230, contract-act-1872 s. 233, contract-act-1872 s. 235, contract-act-1872 s. 237. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.

| Id | Condition | Burden |
|---|---|---|
| P1 | The respondent is a party to the agreement in the respondent's own name and capacity: the document names the respondent, not a company, firm, employer or other person, as the buyer, borrower, client, tenant, supplier or the like | claimant |
| P2 | The respondent, though dealing for another (a company, firm, employer or principal), personally took on the obligation: signed a personal guarantee, expressly agreed to be personally liable, or contracted without disclosing that he acted for another | claimant |
| P3 | The respondent is bound by what its agent or representative did: a document or statement OF THE RESPONDENT ITSELF (an authorisation or appointment, its own acknowledgement of the dealing, its acceptance of the goods or money, a principal-side course of dealing, or a holding-out by the respondent) shows that the person who dealt had its actual, implied or apparent authority. A receipt, order or message signed only by the representative himself does not show his authority; his own assertion is not a principal source (Contract Act ss.186-188, 237). | claimant |
| P4 | The respondent's own statement or document treats the dealing with the claimant as the respondent's own (it speaks of itself as having sold, supplied, lent, let, employed, serviced or been paid) and does not say that the respondent acted for someone else | claimant |
| P5 | Who is bound is not genuinely in issue: the respondent's own statement, documents or conduct treat the dealing as its own (it sells, supplies, lets, services or defends the transaction on the merits) and it nowhere asserts that another person contracted or that the actor lacked authority. The counterparty is then treated as admitted for this proceeding; the legal form of a trading name and any owner's personal obligation remain separate questions | claimant |
| N1 | An admitted document names someone other than the respondent (a company, firm, employer or principal) as the buyer, borrower, customer or other party who owes the obligation, and shows the respondent dealt or signed only on that other person's behalf | respondent |
| N2 | An admitted document shows that, before the dealing relied on, the claimant had actual notice that the actor had no authority to act for the respondent (a withdrawal, termination or warning, including one the claimant acknowledged). Under Contract Act s.208 the termination is effective against a third person once it becomes known to that person, and such notice negates reasonable reliance on earlier holding out (s.237) | respondent |

The claimant must show at least one of these. Section 230: a disclosed agent is not personally bound absent a contract to that effect; its three presumptions are not evaluated. An employee or director ordering for a named company is not thereby personally liable, nor immune: P2 asks whether they personally undertook the obligation. A pretended/unauthorised agent may be personally liable to the misled third party (s.235); that is a claim against the actor, not the principal. N1 answers P1; N2 answers P3. A personal undertaking (P2) is not defeated by N1/N2. P4 and P5 rest on the respondent's own admission or conduct, never the claimant's statement alone. SELF-SOURCE RULE (v6): the representative's own receipt, signature or assertion cannot establish authority; authority must originate with the principal (ss.186-188, 237) or a later ratification (ss.196-197). NOTICE RULE (v6, s.208): termination is effective against a third person only once known to them; a pre-dealing written notice the third party acknowledged defeats later reliance on the former agent's authority, subject to ratification or a fresh grant. TRADING-NAME RULE (v6): a shop or business name on an invoice identifies the trading entity but does not by itself prove who owns it; where the respondent's own conduct admits the dealing, identity as counterparty is treated as admitted (P5) while the owner's personal obligation stays open.

Unresolved legal questions (for a qualified reviewer): Whether silence in pleadings amounts to admission under CPC Order VIII Rule 5 is not decided; P5 rests on positive conduct/merits defence, not silence alone. Whether cash collection is within the usual scope of a sales role in a particular trade is a factual/usage question. Whether retention of a benefit with knowledge is ratification (ss.196-197) on the specific facts. All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

Not formalised, always left unresolved: apparent authority on genuinely disputed principal conduct (s.237) where no notice was given; liability of a pretended agent to the person misled (s.235) as a separate claim; lifting the corporate veil; the s.230 presumptions (merchant abroad, undisclosed principal, principal cannot be sued); constructive versus actual notice of termination; the exact scope removed (orders versus cash collection).

### IN-CIV-DEBT-001 v3: Recovery of a sum due under an agreement (invoice, fee, price, loan)

- Jurisdiction: India. Effective from: 1872-09-01. Depends on: IN-CIV-PARTY-001.
- Provisions: contract-act-1872 s. 37, contract-act-1872 s. 73, sale-of-goods-act-1930 s. 41, sale-of-goods-act-1930 s. 42, sale-of-goods-act-1930 s. 43, sale-of-goods-act-1930 s. 55. Source: Text of the cited provisions as ingested from India Code (legal_data/packs; checksums in statutes.lock.json).
- Verification: provisional: drafted by the system's authors from the text of the cited provisions as held in the corpus; not compared with commentary or case law. Legal review: **not reviewed by a lawyer**.
- Cause of action, chosen when the dispute's own words include: invoice, unpaid, loan, lent, fee, fees, price, balance, payment due, outstanding, instalment, commission, salary, dues, purchase order, consignment, goods sold, accepted the goods, payment for, lot, lots, inspection, rejected, sale of goods, supplied goods, delivery of goods.

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent under which the respondent had to pay the claimant money | claimant |
| E2 | What had to happen for the sum claimed to fall due has happened (the money was lent, the goods delivered, the work done or accepted, the due date passed) | claimant |
| D1 | The respondent has already paid the sum claimed, or part of it (to the claimant or to a person the claimant authorised) | respondent |
| D2 | A condition the agreement attaches to payment has not been met, or the claimant has not done all it had to do | respondent |
| D3 | The buyer lawfully rejected the goods or a distinct part or consignment under an agreed inspection or rejection clause, or under the Sale of Goods Act, 1930 (examination s.41, acceptance s.42, rejected goods s.43), within the time and in the manner agreed, and the rejected part was not accepted; no price is due for that part, while any accepted part remains payable (price action s.55) | respondent |

Remedy eligibility: Payment of the sum shown to be due; interest only if the agreement or a statute provides for it (Interest Act, 1978: discretionary, not evaluated here). Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Deterministic arithmetic: {"type": "multi_line_claim", "claim_lines": "each accepted/due line (invoice, lot, consignment, milestone); a validly rejected line is excluded", "payments": "sum of verified payments and permitted set-offs", "formula": "sum(payable claim lines) - verified payments - established permitted set-offs", "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_debt"}.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Unresolved legal questions (for a qualified reviewer): whether interest should be awarded limitation (the three-year periods of the Limitation Act, 1963 are not computed) All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

Not formalised, always left unresolved: whether interest should be awarded; limitation (the three-year periods of the Limitation Act, 1963 are not computed).

### IN-CIV-REFUND-001 v3: Return of money paid (refund, deposit, advance, booking amount)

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
Deterministic arithmetic: {"type": "refund", "base": "amount paid (deposit, advance, booking amount)", "formula": "base - amounts already returned - established deductions the agreement permits", "floor": 0, "excess_not_awarded": true, "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_refund"}.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Unresolved legal questions (for a qualified reviewer): whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court) consumer-law unfair-term arguments All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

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
Deterministic arithmetic: {"type": "unliquidated", "note": "quantum is for the fact-finder; the engine computes only verified sums and set-offs."}.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Unresolved legal questions (for a qualified reviewer): quantum of unliquidated damages fitness for purpose and merchantable quality (Sale of Goods Act, section 16) All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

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
Deterministic arithmetic: {"type": "agreed_damages_cap", "cap": "sum named in the clause", "note": "s.74 reasonable compensation not exceeding the named sum is for the fact-finder; the engine only checks the arithmetic of the named sum and payments."}.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Unresolved legal questions (for a qualified reviewer): whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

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
Deterministic arithmetic: {"type": "unliquidated", "note": "quantum is for the fact-finder; the engine computes only verified sums and set-offs."}.

Procedural conditions (not evaluated): Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Unresolved legal questions (for a qualified reviewer): quantum of damages specific performance (discretionary under the Specific Relief Act, 1963) All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

Not formalised, always left unresolved: quantum of damages; specific performance (discretionary under the Specific Relief Act, 1963).

### IN-CIV-CONSUMER-001 v2: Consumer complaint: defective goods, deficient service, or a refund the seller's terms allow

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
Deterministic arithmetic: {"type": "price_or_promised_refund", "base": "price or the refund/replacement term the respondent's own terms provide", "formula": "base - refunds/replacements already made; compensation is not computed", "floor": 0, "engine": "ngj.calculation_engine.ledger.RemedyLedger"}.

Procedural conditions (not evaluated): Section 69: a complaint must be filed within two years of the cause of action; computed separately by the jurisdiction engine from the date the party states

Unresolved legal questions (for a qualified reviewer): whether a term is an unfair contract term compensation for harassment or mental agony which relief under section 39 is appropriate All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

Not formalised, always left unresolved: whether a term is an unfair contract term; compensation for harassment or mental agony; which relief under section 39 is appropriate.

### IN-CIV-DEPOSIT-TN-001 v2: Refund of a tenancy security deposit (Tamil Nadu)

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
Deterministic arithmetic: {"type": "deposit_setoff", "base": "security deposit", "deduction_heads": ["rent arrears", "repair cost beyond normal wear", "other contract-permitted sums"], "formula": "deposit - established permitted deductions", "floor": 0, "extent_whole_when": "deductions >= deposit (the defence covers the whole deposit, not 'part')", "excess_not_awarded": true, "engine": "ngj.calculation_engine.ledger.RemedyLedger.compute_refund"}.

Procedural conditions (not evaluated): The commencement date of the Tamil Nadu Act of 2017 and its application to a tenancy made earlier must be checked by a lawyer; the text held is a PRS-prepared copy

Unresolved legal questions (for a qualified reviewer): what is normal wear and tear whether the tenancy is registered as the Act requires and the effect if it is not All rules are machine drafts and require review by a qualified Indian lawyer before consequential use. Limitation periods under the Limitation Act, 1963 are not computed except the consumer two-year period. Whether a clause is a penalty or reasonable compensation under s.74 is for the fact-finder. The legal form of a trading name (proprietorship, partnership, company) and an owner's personal obligation are not finally determined.

Not formalised, always left unresolved: what is normal wear and tear; whether the tenancy is registered as the Act requires and the effect if it is not.
