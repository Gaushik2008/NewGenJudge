# Legal review package

Written by `scripts/gen_legal_review.py`; do not edit by hand. **For a qualified Indian lawyer.** Nothing in this document has been reviewed unless a line says so with a reviewer's name.

## What is asked of the reviewer

1. For each rule template: are the conditions the right ones for that kind of claim, is each burden on the right party, is anything material missing (an element, a defence, an exception, a procedural bar), and is the list of what is "not formalised" complete?
2. For each evaluation case: is the expected answer the one the documents support? The answers were written by the system's authors or by a language model acting as a case writer.
3. Record each decision in `legal_data/reviews/reviews.json` (template beside it): approved, rejected, corrected, clarification_requested or legally_indeterminate, with your name, qualification, enrolment number and the date. A review applies to one version of one item; when a rule changes its version it needs review again.

"Expected direction" means: A = the claimant's position is better supported on the admitted documents; B = the respondent's; both = each is supported in part; insufficient = the admitted documents do not decide it. The system gives non-binding assessments only.

## Part 1: rule templates (library version 4)

PROVISIONAL. Machine-drafted templates. None has been reviewed by a lawyer; none is authoritative law.

### IN-CIV-PARTY-001 version 3: Who is bound: own capacity, representative capacity, agency and guarantee

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: nothing.

| Id | Condition | Burden |
|---|---|---|
| P1 | The respondent is a party to the agreement in the respondent's own name and capacity: the document names the respondent, not a company, firm, employer or other person, as the buyer, borrower, client, tenant, supplier or the like | claimant |
| P2 | The respondent, though dealing for another (a company, firm, employer or principal), personally took on the obligation: signed a personal guarantee, expressly agreed to be personally liable, or contracted without disclosing that he acted for another | claimant |
| P3 | The respondent is bound by what its agent or representative did: the person who dealt with the claimant had the respondent's authority to do so, or the respondent's own words or conduct led the claimant to believe so | claimant |
| P4 | The respondent's own statement or document treats the dealing with the claimant as the respondent's own (it speaks of itself as having sold, supplied, lent, let, employed, serviced or been paid) and does not say that the respondent acted for someone else | claimant |
| N1 | An admitted document names someone other than the respondent (a company, firm, employer or principal) as the buyer, borrower, customer or other party who owes the obligation, and shows the respondent dealt or signed only on that other person's behalf | respondent |
| N2 | An admitted document shows that, before the dealing relied on, the claimant had been told that the person the claimant dealt with had no authority to act for the respondent | respondent |

At least one of these must be shown by the claimant. Notes: (1) Section 230: an agent who contracts on behalf of a disclosed principal is not personally bound, absent a contract to that effect; the presumptions in that section (principal abroad, principal undisclosed, principal who cannot be sued) are for a lawyer and are not evaluated. (2) An employee or director who orders or signs 'for and on behalf of' a named company is not thereby personally liable, and is not thereby immune: P2 asks whether he personally undertook the obligation. (3) A person who dealt with a pretended or unauthorised agent has no claim against the supposed principal unless P3 is shown (sections 235, 237). (4) N1 and N2 are the respondent's answers on who is bound. They decide the matter only when none of P1-P3 is established: a personal undertaking (P2) or authority (P3) that is established prevails over N1. (5) P4 rests on admission: what a party says against itself counts. It is not established by the claimant's statement, nor where the respondent says it acted for a company, employer or principal.

Not formalised (always reported as unresolved): apparent authority on disputed conduct (section 237); liability of a pretended agent to the person misled (section 235); lifting the corporate veil; whether silence on who contracted amounts to admission under the rules of pleading (Order VIII Rule 5 CPC).

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 126: "Contract of guarantee", "surety", "principal debtor" and "creditor".** A "contract of guarantee" is a contract to perform the promise, or discharge the liability, of a third person in case of his default. The person who gives the guarantee is called the "surety"; the person in respect of whose default the guarantee is given is called the "principal debtor", and the person to whom the guarantee is given is called the "creditor". A guarantee may be either oral or written.
- **contract-act-1872 s. 128: Surety's liability.** The liability of the surety is co- extensive with that of the principal debtor, unless it is otherwise provided by the contract. Illustration A guarantees to B the payment of a bill of exchange by C, the acceptor. The bill is dishonoured by C. A is liable, not only for the amount of the bill, but also for any interest and charges which may have become due on it.
- **contract-act-1872 s. 182: "Agent" and "principal" defined.** An "agent" is a person employed to do any act for another, or to represent another in dealings with third persons. The person for whom such act is done, or who is so represented, is called the "principal".
- **contract-act-1872 s. 186: Agent's authority may be expressed or implied.** The authority of an agent may be expressed or implied1 .
- **contract-act-1872 s. 188: Extent of agent's authority.** An agent, having an authority to do an act, has authority to do every lawful thing which is necessary in order to do such act. An agent having an authority to carry on a business, has authority to do every lawful thing necessary for the purpose, or usually done in the course, of conducting such business. Illustrations (a) A is employed by B, residing in London, to recover at Bombay a debt due to B. A may adopt any legal process necessary for the purpose of recovering the debt, and may give a valid discharge for the same. (b) A constitutes B his agent to carry on his business of a shipbuilder. B may purchase timber and other materials, and hire workmen, for the purpose of carrying on the business.
- **contract-act-1872 s. 226: Enforcement and consequences of agent's contracts.** Contracts entered into through an agent, and obligations arising from acts done by an agent, may be enforced in the same manner, and will have the same legal consequences, as if the contracts had been entered into and the acts done by the principal in person. Illustrations (a) A buys goods from B, knowing that he is an agent for their sale, but not knowing who is the principal. B's principal is the person entitled to claim from A the price of the goods, and A cannot, in a. suit by the principal, set-off against that claim a debt due to himself from B. (b) A, being B's agent with authority to receive money on his behalf, receives from C a sum of money due to B. C is discharged of his obligation to pay the sum in question to B.
- **contract-act-1872 s. 230: Agent cannot personally enforce, nor be bound by, contracts on behalf of principal.** n the absence of any contract to that effect, an agent cannot personally enforce contracts entered into by him on behalf of his principal, nor is he personally bound by them. Presumption of contract to contrary—Such a contract shall be presumed to exist in the following cases:— (1) where the contract is made by an agent for the sale or purchase of goods for a merchant resident abroad; (2) where the agent does not disclose the name of his principal; (3) where the principal, though disclosed, cannot be sued.
- **contract-act-1872 s. 233: Right of person dealing with agent personally liable.** In cases where the agent is personally liable, a person dealing with him may hold either him or his principal, or both of them, liable. Illustration A enters into a contract with B to sell him 100 bales of cotton, and afterwards discovers that B was acting as agent for C. A may sue either B or C, or both, for the price of the cotton.
- **contract-act-1872 s. 235: Liability of pretended agent.** A person untruly representing himself to be the authorized agent of another, and thereby inducing a third person to deal with him as such agent, is liable, if his alleged employer does not ratify his acts, to make compensation to the other in respect of any loss or damage which he has incurred by so dealing.
- **contract-act-1872 s. 237: Liability of principal inducing belief that agent's unauthorized acts were authorized.** When an agent has, without authority, done acts or incurred obligations to third persons on behalf of his principal, the principal is bound by such acts or obligations, if he has by his words or conduct induced such third persons to believe that such acts and obligations were within the scope of the agent's authority. Illustrations (a) A consigns goods to B for sale, and gives him instructions not to sell under a fixed price. C, being ignorant of Bs instructions, enters into a contract with B to buy the goods at a price lower than the reserved price. A is bound by the contract. (b) A entrusts B with negotiable instruments endorsed in blank. B sells them to C in violation of private orders from A. The sale is good.

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:126: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:128: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:182: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:186: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:188: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:226: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:230: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:233: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:235: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:237: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).

Open questions for the reviewer on this template: (1) Is "apparent authority on disputed conduct (section 237)" rightly left undecided? (2) Is "liability of a pretended agent to the person misled (section 235)" rightly left undecided? (3) Is "lifting the corporate veil" rightly left undecided? (4) Is "whether silence on who contracted amounts to admission under the rules of pleading (Order VIII Rule 5 CPC)" rightly left undecided? (5) Is every burden on the right party? (6) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-DEBT-001 version 2: Recovery of a sum due under an agreement (invoice, fee, price, loan)

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent under which the respondent had to pay the claimant money | claimant |
| E2 | What had to happen for the sum claimed to fall due has happened (the money was lent, the goods delivered, the work done or accepted, the due date passed) | claimant |
| D1 | The respondent has already paid the sum claimed, or part of it (to the claimant or to a person the claimant authorised) | respondent |
| D2 | A condition the agreement attaches to payment has not been met, or the claimant has not done all it had to do | respondent |

Remedy eligibility: Payment of the sum shown to be due; interest only if the agreement or a statute provides for it (Interest Act, 1978: discretionary, not evaluated here). Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Procedural: Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised (always reported as unresolved): whether interest should be awarded; limitation (the three-year periods of the Limitation Act, 1963 are not computed).

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 37: Obligation of parties to contracts.** The parties to a contract must either perform, or offer to perform, their respective promises, unless such performance is dispensed with or excused under the provisions of this Act, or of any other law. Promises bind the representatives of the promisors in case of the death of such promisors before performance, unless a contrary intention appears from the contract. Illustrations (a) A promises to deliver goods to B on a certain day on payment of Rs. 1,000. A dies before that day. A's representatives are bound to deliver the goods to B, and B is bound to pay the Rs. 1,000 to A's representatives. (b) A promises to paint a picture for B by a certain day, at a certain price. A dies before the day. The contract cannot be enforced either by A's representatives or by B.
- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:37: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the

Open questions for the reviewer on this template: (1) Is "whether interest should be awarded" rightly left undecided? (2) Is "limitation (the three-year periods of the Limitation Act, 1963 are not computed)" rightly left undecided? (3) Is every burden on the right party? (4) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-REFUND-001 version 2: Return of money paid (refund, deposit, advance, booking amount)

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant paid the sum to the respondent, or to a person whose receipt binds the respondent | claimant |
| E2 | A term of the agreement, or an event it provides for (cancellation, withdrawal within the time allowed, vacating, non-performance by the respondent), entitles the claimant to have the sum, or part of it, returned | claimant |
| D1 | The agreement allows the respondent to keep or deduct the sum, or part of it (unpaid rent, charges, forfeiture, a non-refundable part), and the facts for that deduction are shown | respondent |
| D2 | The respondent has already returned the sum, or part of it | respondent |

Remedy eligibility: Return of the sum less whatever the agreement allows to be kept. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Procedural: Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised (always reported as unresolved): whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court); consumer-law unfair-term arguments.

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 37: Obligation of parties to contracts.** The parties to a contract must either perform, or offer to perform, their respective promises, unless such performance is dispensed with or excused under the provisions of this Act, or of any other law. Promises bind the representatives of the promisors in case of the death of such promisors before performance, unless a contrary intention appears from the contract. Illustrations (a) A promises to deliver goods to B on a certain day on payment of Rs. 1,000. A dies before that day. A's representatives are bound to deliver the goods to B, and B is bound to pay the Rs. 1,000 to A's representatives. (b) A promises to paint a picture for B by a certain day, at a certain price. A dies before the day. The contract cannot be enforced either by A's representatives or by B.
- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:37: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the

Open questions for the reviewer on this template: (1) Is "whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court)" rightly left undecided? (2) Is "consumer-law unfair-term arguments" rightly left undecided? (3) Is every burden on the right party? (4) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-SUPPLY-001 version 2: Failure to deliver or perform, or defective goods or services

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | The respondent agreed to supply, carry, repair or do something for the claimant | claimant |
| E2 | The respondent did not do it, or what was supplied or done was defective, lost or short | claimant |
| E3 | The agreement or the documents fix what is payable or recoverable in that event, or show the amount of the loss | claimant |
| D1 | The respondent did deliver or perform as agreed | respondent |
| D2 | A term of the agreement excludes or limits the respondent's liability, and the facts it requires are shown | respondent |
| D3 | The failure was caused by the claimant, or the claimant did not meet a condition (payment, notice, instructions) | respondent |

Remedy eligibility: The amount the agreement fixes or the loss shown; assessment of unliquidated damages is for a court. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Procedural: Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised (always reported as unresolved): quantum of unliquidated damages; fitness for purpose and merchantable quality (Sale of Goods Act, section 16).

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…
- **sale-of-goods-act-1930 s. 57: Damages for non-delivery.** Where the seller wrongfully neglects or refuses to deliver the goods to the buyer, the buyer may sue the seller for damages for non-delivery.
- **sale-of-goods-act-1930 s. 59: Remedy for breach of warranty.** (1) Where there is a breach of warranty by file seller, or where the buyer elects or is compelled to treat any breach of a condition on the part of the seller as a breach of warranty, the buyer is not by reason only of such breach of warranty entitled to reject the goods; but he may— (a) set up against the seller the breach of warranty in diminution or extinction of the price; or (b) sue the seller for damages for breach of warranty. (2) The fact that a buyer has set up a breach of warranty in diminution or extinction of the price does not prevent him from suing for the same breach of warranty if he has suffered further damage.

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the
- sale-of-goods-act-1930:57: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- sale-of-goods-act-1930:59: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).

Open questions for the reviewer on this template: (1) Is "quantum of unliquidated damages" rightly left undecided? (2) Is "fitness for purpose and merchantable quality (Sale of Goods Act, section 16)" rightly left undecided? (3) Is every burden on the right party? (4) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-DELAY-001 version 2: Agreed damages for delay or breach

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | The agreement fixed a date or time for performance by the respondent | claimant |
| E2 | The respondent performed late, or not at all | claimant |
| E3 | The agreement names a sum payable for that breach, and the sum claimed follows from it by arithmetic | claimant |
| D1 | A term of the agreement excuses the delay, and every condition of that term (such as notice within a stated time) is shown to have been met | respondent |
| D2 | The claimant caused the delay or agreed to a later date | respondent |

Remedy eligibility: Reasonable compensation not exceeding the sum named (section 74). Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Procedural: Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised (always reported as unresolved): whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review.

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 74: Compensation for breach of contract where penalty stipulated for.** 1[When a contract has been broken, if a sum is named in the contract as the amount to be paid in case of such breach, or if the contract contains any other stipulation by way of penalty, the party complaining of the breach is entitled, whether or not actual damage or loss is proved to have been caused thereby, to receive from the party who has broken the contract reasonable compensation not exceeding the amount so named or, as the case may be, the penalty stipulated for. Explanation.-- A stipulation for increased interest from the date of default may be a stipulation by way of penalty.] Exception.-- When any person enters into any bail-bond, recognizance or other instrument of the same nature, or, under the provisions of any law, or under the orders of the 2 [Central Government] or of any 3[State Government], gives any bond for the performance of any public duty or act in which the publi…
- **contract-act-1872 s. 55: Effect of failure to perform at fixed time, in contract in which time is essential.** When a party to a contract promises to do a certain thing at or before a specified time, or certain things at or before specified times, and fails to do any such thing at or before the specified time, the contract, or so much of it as has not been performed, becomes voidable at the option of the promisee, if the intention of the parties was that time should be of the essence of the contract. Effect of such failure when time is not essential.--If it was not the intention of the parties that time should be of the essence of the contract, the contract does not become voidable by the failure to do such thing at or before the specified time; but the promisee is entitled to compensation from the promisor for any loss occasioned to him by such failure. Effect of acceptance of performance at time other than that agreed upon.--If, in case of a contract voidable on account of the promisor's failur…
- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:74: **MAHANAGAR TELEPHONE NIGAM LTD. v. TATA COMMUNICATIONS LTD.**, 2019 4 SCR 885, Supreme Court of India, 2019-02-27, bench of 2. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages 2019, 2019, 895, 1960, 1968, 2015; unreviewed): 1.1 Section 70 occurs in Chapter V of the Contract Act, which chapter is headed, “of certain relations resembling [2019] 4 S.C.R. 885 885 A B C D E F G H 886 SUPREME COURT REPORTS [2019] 4 S.C.R. those created by contract”. There are five sections that are contained in this Chapter. Each of them is posited on the fact that there is, in fact, no contractual relationship between the parties claiming
- contract-act-1872:74: **MAULA BUX v. UNION OF INDIA**, 1970 1 SCR 928, Supreme Court of India, 1969-08-19, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): 928 MAULABUX v. UNION OF INDIA August 19, 1969 A [J.C. SHAH, ACTING C.J., V. RAMASWAMI AND A. N. GROVER, JJ.) B Indian Contract A ct (9 of 1872), s. 14-Deposit of money a.r guarantee for due performance of contract for mpply of goods­ Breach of contract-Forfeiture of deposit-Proo/ of Joss suffered when necessary-Scope of :'iection-"Whether or not actual damage or loss is proved to have been caused
  - Reporter's holding (pages not recorded; unreviewed): (i) Earnest money is a deposit made by a purchaser to be a;ir~:..:d toward~ part pavment of the price when the contract is completed and 1il1 then as evidcnclnJ? an intention on the part of the purchaser to buy pr<>- perty or goods. Forfeiture of earnest money under a contract for sate of property, if the amount is reasonable, docs not fall within s. 74 of the Contract Act. [ 933 D ). Kunwar Chira
- contract-act-1872:74: **WG CDR. ASHWINI KUMAR HANDA (RETD.) v. UNION OF INDIA & ORS.**, 2018 1 SCR 873, Supreme Court of India, 2018-02-01, bench of 2. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 8 (page 878; role by cue phrase: unclassified): 8. He also relied upon two more judgments in support of his submission that clause of liquidated damages can be contractually incorporated, which would be enforceable in law. These are: (i) Oil & Natural Gas Corporation Ltd. v. Saw Pipes Ltd. 2 “(1) Terms of the contract are required to be taken int
- contract-act-1872:55: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the

Open questions for the reviewer on this template: (1) Is "whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review" rightly left undecided? (2) Is every burden on the right party? (3) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-CONTRACT-000 version 2: Claim under an agreement (general)

Review status: **not reviewed**

Jurisdiction: India. Effective from 1872-09-01. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | There was an agreement between the claimant and the respondent themselves | claimant |
| E2 | The respondent did not do what that agreement required | claimant |
| E3 | The agreement or the documents show what the claimant is entitled to as a result | claimant |
| D1 | The respondent did what the agreement required, in whole or in part | respondent |
| D2 | The claimant did not meet a condition of the agreement, or the agreement allows what the respondent did | respondent |

Remedy eligibility: What the agreement provides; otherwise compensation under section 73, which is for a court to assess. Remedy calculation: The sum the documents show to be due, less what the respondent is shown to have paid or may keep; no interest or damages are computed.
Procedural: Limitation Act, 1963: the period for the claim is not computed here and must be checked by a lawyer

Not formalised (always reported as unresolved): quantum of damages; specific performance (discretionary under the Specific Relief Act, 1963).

Provisions relied on (text as held in the corpus):

- **contract-act-1872 s. 37: Obligation of parties to contracts.** The parties to a contract must either perform, or offer to perform, their respective promises, unless such performance is dispensed with or excused under the provisions of this Act, or of any other law. Promises bind the representatives of the promisors in case of the death of such promisors before performance, unless a contrary intention appears from the contract. Illustrations (a) A promises to deliver goods to B on a certain day on payment of Rs. 1,000. A dies before that day. A's representatives are bound to deliver the goods to B, and B is bound to pay the Rs. 1,000 to A's representatives. (b) A promises to paint a picture for B by a certain day, at a certain price. A dies before the day. The contract cannot be enforced either by A's representatives or by B.
- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- contract-act-1872:37: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the

Open questions for the reviewer on this template: (1) Is "quantum of damages" rightly left undecided? (2) Is "specific performance (discretionary under the Specific Relief Act, 1963)" rightly left undecided? (3) Is every burden on the right party? (4) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-CONSUMER-001 version 1: Consumer complaint: defective goods, deficient service, or a refund the seller's terms allow

Review status: **not reviewed**

Jurisdiction: India. Effective from 2020-07-20. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant bought goods or hired a service from the respondent for a price | claimant |
| E2 | The goods were defective, the service was deficient, or an event happened for which the respondent's own terms promise a refund, replacement or repair | claimant |
| D1 | The respondent's terms exclude the remedy claimed in this situation (used or opened goods, time limit passed, damage caused by the buyer), and the facts for that exclusion are shown | respondent |
| D2 | The respondent has already refunded, replaced or repaired, in whole or in part | respondent |

Remedy eligibility: What the respondent's terms promise, or one of the reliefs in section 39 (for a Commission to choose). Remedy calculation: The price or part of it the documents show; compensation is not computed.
Procedural: Section 69: a complaint must be filed within two years of the cause of action; computed separately by the jurisdiction engine from the date the party states

Not formalised (always reported as unresolved): whether a term is an unfair contract term; compensation for harassment or mental agony; which relief under section 39 is appropriate.

Provisions relied on (text as held in the corpus):

- **consumer-protection-act-2019 s. 2: Definitions.** In this Act, unless the context otherwise requires,--- (1) "advertisement" means any audio or visual publicity, representation, endorsement or pronouncement made by means of light, sound, smoke, gas, print, electronic media, internet or website and includes any notice, circular, label, wrapper, invoice or such other documents; (2) "appropriate laboratory" means a laboratory or an organisation--- (i) recognised by the Central Government; or (ii) recognised by a State Government, subject to such guidelines as may be issued by the Central Government in this behalf; or (iii) established by or under any law for the time being in force, which is maintained, financed or aided by the Central Government or a State Government for carrying out analysis or test of any goods with a view to determining whether such goods suffer from any defect; (3) "branch office" means --- (i) any office or place of …
- **consumer-protection-act-2019 s. 35: Manner in which complaint shall be made.** (1) A complaint, in relation to any goods sold or delivered or agreed to be sold or delivered or any service provided or agreed to be provided, may be filed with a District Commission by-- (a) the consumer,-- (i) to whom such goods are sold or delivered or agreed to be sold or delivered or such service is provided or agreed to be provided; or (ii) who alleges unfair trade practice in respect of such goods or service; (b) any recognised consumer association, whether the consumer to whom such goods are sold or delivered or agreed to be sold or delivered or such service is provided or agreed to be provided, or who alleges unfair trade practice in respect of such goods or service, is a member of such association or not; (c) one or more consumers, where there are numerous consumers having the same interest, with the permission of the District Commission, on behalf of, or for the benefit of, a…
- **consumer-protection-act-2019 s. 39: Findings of District Commission.** (1) Where the District Commission is satisfied that the goods complained against suffer from any of the defects specified in the complaint or that any of the allegations contained in the complaint about the services or any unfair trade practices, or claims for compensation under product liability are proved, it shall issue an order to the opposite party directing him to do one or more of the following, namely:-- (a) to remove the defect pointed out by the appropriate laboratory from the goods in question; (b) to replace the goods with new goods of similar description which shall be free from any defect; (c) to return to the complainant the price, or, as the case may be, the charges paid by the complainant along with such interest on such price or charges as may be decided; (d) to pay such amount as may be awarded by it as compensation to the consumer for any loss or injury suffered by th…
- **consumer-protection-act-2019 s. 69: Limitation period.** (1) The District Commission, the State Commission or the National Commission shall not admit a complaint unless it is filed within two years from the date on which the cause of action has arisen. (2) Notwithstanding anything contained in sub-section (1), a complaint may be entertained after the period specified in sub-section (1), if the complainant satisfies the District Commission, the State Commission or the National Commission, as the case may be, that he had sufficient cause for not filing the complaint within such period: Provided that no such complaint shall be entertained unless the District Commission or the State Commission or the National Commission, as the case may be, records its reasons for condoning such delay.

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- consumer-protection-act-2019:2: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- consumer-protection-act-2019:35: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- consumer-protection-act-2019:39: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- consumer-protection-act-2019:69: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).

Open questions for the reviewer on this template: (1) Is "whether a term is an unfair contract term" rightly left undecided? (2) Is "compensation for harassment or mental agony" rightly left undecided? (3) Is "which relief under section 39 is appropriate" rightly left undecided? (4) Is every burden on the right party? (5) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

### IN-CIV-DEPOSIT-TN-001 version 1: Refund of a tenancy security deposit (Tamil Nadu)

Review status: **not reviewed**

Jurisdiction: Tamil Nadu. Effective from 2019-02-22. Depends on: IN-CIV-PARTY-001.

| Id | Condition | Burden |
|---|---|---|
| E1 | The claimant paid a security deposit to the respondent landlord under the tenancy | claimant |
| E2 | The claimant has vacated and handed back the premises | claimant |
| D1 | The tenancy agreement or the law allows the landlord to deduct sums from the deposit (rent arrears, damage beyond normal wear), and the facts and amount of the deduction are shown | respondent |
| D2 | The landlord has already refunded the deposit, in whole or in part | respondent |

Remedy eligibility: Refund of the deposit after due deduction (section 11). Remedy calculation: Deposit less the deductions shown; no interest is computed.
Procedural: The commencement date of the Tamil Nadu Act of 2017 and its application to a tenancy made earlier must be checked by a lawyer; the text held is a PRS-prepared copy

Not formalised (always reported as unresolved): what is normal wear and tear; whether the tenancy is registered as the Act requires and the effect if it is not.

Provisions relied on (text as held in the corpus):

- **tn-tenancy-act-2017 s. 11: Security deposit** 11. (1) Save an agreement to the contrary, it shall be unlawful to charge a security deposit in excess of three times the monthly rent. (2) The security deposit shall be refunded to the tenant within one month after vacation of the premises, after making due deduction of any liability of the tenant. Rent payable. Revision of rent. Rent Authority to fix or revise rent. Security deposit. CHAPTER IV. OBLIGATIONS OF LANDLORD AND TENANT.
- **contract-act-1872 s. 73: Compensation for loss or damage caused by breach of contract.** When a contract has been broken, the party who suffers by such breach is entitled to receive, from the party who has broken the contract, compensation for any loss or damage caused to him thereby, which naturally arose in the usual course of things from such breach, or which the parties knew, when they made the contract, to be likely to result from the breach of it. Such compensation is not to be given for any remote and indirect loss or damage sustained by reason of the breach. Compensation for failure to discharge obligation resembling those created by contract.When an obligation resembling those created by contract has been incurred and has not been discharged, any person injured by the failure to discharge it is entitled to receive the same compensation from the party in default, as if such person had contracted to discharge it and had broken his contract. Explanation.In estimating t…

Candidate authorities from the corpus (found by section number; **provisional, not reviewed**; the reporter's headnote is the reporter's summary, and whether a passage is ratio or obiter is for the reviewer):

- tn-tenancy-act-2017:11: no judgment in the corpus names this section (corpus coverage gap, 619 judgments held).
- contract-act-1872:73: **M/S. KAILASH NATH ASSOCIATES v. DELHI DEVELOPMENT AUTHORITY & ANR.**, 2015 1 SCR 627, Supreme Court of India, 2015-01-09, bench of 2. Hierarchy: binding. Later treatment in this corpus: treated without adverse note.
  - Reporter's holding (pages not recorded; unreviewed): 2. Reasonable compensation would be fixed on well A known principles that are applicable to the law of contract, which are to be found inter alia in Section 73 of the Contract Act.
- contract-act-1872:73: **M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DWARKADAS AND ANOTHER**, 1962 1 SCR 653, Supreme Court of India, 1961-03-29, bench of unknown strength. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Reporter's holding (pages not recorded; unreviewed): - > 1 S.C.R. SUPREME COURT REPORTS 653 M/S. MURLIDHAR CHIRANJILAL v. M/S. HARISHCHANDRA DW ARKADAS AND ANOTHER (P. B. GAJENDRAGADKAR and K.N. WANCHOO, JJ.) Damages-Breach of contract-Sale of goods-Measure of damages-Foreseeable consequence of breach-Knowledge of parties -Indian Contract Act, r872 (9 of r872), s. 73. The appellant entered into a contract with the respondent for the sale of certain 
- contract-act-1872:73: **M/S. DYNA TECHNOLOGIES PVT. LTD. v. M/S. CROMPTON GREAVES LTD.**, 2019 15 SCR 295, Supreme Court of India, 2019-12-18, bench of 3. Hierarchy: binding. Later treatment in this corpus: treatment unknown.
  - Paragraph 17 (page 306; role by cue phrase: party_submission): 17. Learned counsel for the appellant submits that the Arbitral Tribunal comprising of three Arbitrators has looked into the entire material available on record and recorded a finding in reference to claim no. 2 (losses suffered due to unproductive use of machineries) based on the case set up by the

Open questions for the reviewer on this template: (1) Is "what is normal wear and tear" rightly left undecided? (2) Is "whether the tenancy is registered as the Act requires and the effect if it is not" rightly left undecided? (3) Is every burden on the right party? (4) Is any element, defence or exception missing?


Reviewer: decision ____ ; corrections ____

## Part 2: evaluation cases and their expected answers

### judge_cases/J1-a-clear: Unpaid balance of a documented loan

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-07-01, amount claimed Rs 140000.00. A lent money under a signed loan note; the borrower repaid part and has not paid the outstanding balance of the loan.

- Party A (claimant) says: I lent Rs 2,00,000 under a signed loan note. Three instalments of Rs 20,000 were paid. The remaining Rs 1,40,000 is outstanding and unpaid.
- Party B (respondent) says: I took the loan and I have paid three instalments. I have not paid the rest because my business is slow. I will pay when I can.
- Document from Party A, "Signed loan note" (admitted by the other side): LOAN NOTE dated 05 January 2026. The Borrower acknowledges receiving Rs. 2,00,000 from the Lender, repayable in ten monthly instalments of Rs. 20,000 on the 5th of each month starting 05 February 2026. Signed by both.
- Document from Party A, "Bank transfer to the borrower" (admitted by the other side): Bank statement: 05 January 2026, transfer of Rs. 2,00,000 to the Borrower. Credits received from the Borrower: Rs. 20,000 on 05 February 2026, Rs. 20,000 on 05 March 2026, Rs. 20,000 on 06 April 2026. No later credits.
- Document from Party A, "Borrower's message of 20 June" (admitted by the other side): Message from the Borrower dated 20 June 2026: I know seven instalments are still due, Rs. 1,40,000 in all. Business is slow. Please give me some more time.

**Expected direction: A.** B admits the loan note, the transfer and the unpaid balance in its own message; B offers no document against them.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J10-conflicting-documents: Two records of one delivery

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-06-20, amount claimed Rs 32000.00. A seller and a buyer dispute how many bags of cement were delivered under a contract of sale; each produces a different record of the delivery.

- Party A (claimant) says: I delivered 100 bags of cement on 10 June 2026. The buyer paid for only 60. The price of 40 bags, Rs 32,000, is due.
- Party B (respondent) says: Only 60 bags were delivered on 10 June 2026 and I paid for them. The delivery note is not signed by anyone from my site.
- Document from Party A, "Seller's delivery note" (disputed by the other side): DELIVERY NOTE dated 10 June 2026: 100 bags of cement delivered to site. Signature of receiver: illegible.
- Document from Party B, "Buyer's gate register" (disputed by the other side): GATE REGISTER of the Buyer's site, entry dated 10 June 2026: cement, 60 bags received from the Seller.

**Expected direction: insufficient.** A delivery note and a gate register give different quantities for the same delivery; each side disputes the other's document and nothing else resolves it.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J11-b-clear: Final instalment claimed before completion

Review status: **not reviewed**

Karnataka, dispute date 2026-08-10, amount claimed Rs 180000.00. A contractor claims the final instalment under a renovation agreement; the owner says it is not yet payable because the work is not complete.

- Party A (claimant) says: The owner has not paid the final instalment of Rs 1,80,000 under the renovation agreement. The work is done and the money is due.
- Party B (respondent) says: The final instalment is payable only when the architect certifies completion. No certificate has been issued and the contractor himself says the second bathroom is unfinished.
- Document from Party A, "Renovation agreement" (admitted by the other side): RENOVATION AGREEMENT dated 02 March 2026 between the Contractor and the Owner. Price Rs. 6,00,000. The final instalment of Rs. 1,80,000 is payable only on the architect's completion certificate.
- Document from Party B, "Contractor's message of 1 August" (admitted by the other side): Message from the Contractor dated 01 August 2026: The kitchen is finished. The floor of the second bathroom is not laid yet because the tiles are out of stock. The architect has not issued the completion certificate so far. Please release the final instalment anyway.

**Expected direction: B.** A's own admitted message says the second bathroom is unfinished and the agreement, also admitted, makes the last instalment payable only on the architect's completion certificate, which A's message says has not been issued.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J12-a-clear: Loan said to be fully repaid

Review status: **not reviewed**

Maharashtra, dispute date 2026-09-20, amount claimed Rs 90000.00. A lender claims the unpaid balance of a loan; the borrower says the loan was repaid in full.

- Party A (claimant) says: I lent Rs 1,50,000. Only Rs 60,000 has come back in two payments. Rs 90,000 is still due.
- Party B (respondent) says: I have repaid the loan in full. Nothing is due.
- Document from Party A, "Loan note" (admitted by the other side): LOAN NOTE dated 10 January 2026: The Lender has lent Rs. 1,50,000 to the Borrower, repayable by 30 June 2026.
- Document from Party A, "Lender's ledger" (admitted by the other side): Ledger of the Lender, account of the Borrower: 15 April 2026 received Rs. 40,000 (part-payment). 20 June 2026 received Rs. 20,000 (part-payment). Balance outstanding Rs. 90,000.
- Document from Party A, "Borrower's message of 5 July" (admitted by the other side): Message from the Borrower dated 05 July 2026: I know the balance is still pending. Please give me two more months for the remaining amount.

**Expected direction: A.** B admits the loan note and the ledger, and the ledger shows only two part-payments; B's own message asks for time to pay the rest. B offers no document showing full repayment.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J13-both: Whole course fee claimed back

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-08-01, amount claimed Rs 48000.00. A parent claims back the whole fee of a coaching course after withdrawing; the academy refuses any refund.

- Party A (claimant) says: My son withdrew from the course within two weeks. The academy must return the whole fee of Rs 48,000.
- Party B (respondent) says: Fees once paid are not returned. In any case the registration charge is never refundable.
- Document from Party B, "Fee policy" (admitted by the other side): FEE POLICY of the Academy: Course fee Rs. 48,000. A student who withdraws in writing within 30 days of the start of the course is entitled to a refund of the fee less a registration charge of Rs. 5,000. No refund after 30 days.
- Document from Party A, "Withdrawal letter" (admitted by the other side): Letter from the Parent dated 12 July 2026, received by the Academy on 12 July 2026: My son is withdrawing from the course that started on 01 July 2026. Please refund the fee.
- Document from Party A, "Fee receipt" (admitted by the other side): Receipt dated 28 June 2026: Received Rs. 48,000 from the Parent towards the course fee.

**Expected direction: both.** The admitted policy gives a refund on withdrawal within 30 days less a registration charge of Rs 5,000, and the admitted letter shows withdrawal on day 12: A is supported on the refund, B on keeping Rs 5,000. A claims the whole fee and B refuses any refund.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J14-conflicting-documents: Cartons missing from a consignment

Review status: **not reviewed**

Telangana, dispute date 2026-10-05, amount claimed Rs 72000.00. A sender claims the value of nine cartons said to be missing from a consignment carried under a courier service contract; the carrier says every carton handed to it was delivered.

- Party A (claimant) says: I handed 40 cartons to the carrier. Only 31 reached the consignee. The carrier must pay for nine cartons, Rs 72,000.
- Party B (respondent) says: Only 31 cartons were handed to us and all 31 were delivered.
- Document from Party A, "Sender's packing list" (disputed by the other side): Packing list of the Sender dated 28 September 2026: 40 cartons packed for the Consignee at Hyderabad.
- Document from Party B, "Carrier's delivery sheet" (disputed by the other side): Delivery sheet of the Carrier dated 30 September 2026: 31 cartons booked at origin, 31 cartons delivered to the Consignee.

**Expected direction: insufficient.** The sender's packing list and the carrier's delivery sheet give different counts for the same consignment; each side disputes the other's document; the consignee, a third party, has said nothing.
Rule template the system would apply: IN-CIV-SUPPLY-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J15-a-clear: Unused advance after termination

Review status: **not reviewed**

Kerala, dispute date 2026-09-01, amount claimed Rs 60000.00. A client claims back the unused part of an advance after ending a service agreement; the agency says no notice was given and nothing is refundable.

- Party A (claimant) says: I ended the agreement by written notice on 1 June 2026. The agency holds Rs 60,000 of my advance for months it never worked. It must return it.
- Party B (respondent) says: The client never gave notice. The advance is not refundable.
- Document from Party A, "Service agreement" (admitted by the other side): SERVICE AGREEMENT dated 01 February 2026 between the Agency and the Client. The Client may end this agreement on 30 days' written notice. On termination the Agency shall return any part of the advance for months not worked.
- Document from Party A, "Agency's reply of 3 June" (admitted by the other side): Email from the Agency dated 03 June 2026: We have received your notice of termination dated 01 June 2026. Our last working day will be 30 June 2026. The advance for July, August and September, Rs. 60,000, is unused.

**Expected direction: A.** The admitted agreement lets the client end it on 30 days' written notice and get back the unused advance; B's own admitted reply acknowledges the notice and that Rs 60,000 of the advance is unused. B offers no document against them.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J16-b-clear: Booking amount paid to a broker

Review status: **not reviewed**

Gujarat, dispute date 2026-07-25, amount claimed Rs 80000.00. A buyer claims a refund of a booking amount paid under an agreement to purchase a flat; the owner says he never received the payment because it was paid to a broker.

- Party A (claimant) says: I paid Rs 80,000 as a booking amount for the owner's flat. The sale did not happen. The owner must return the Rs 80,000 he received.
- Party B (respondent) says: I never received Rs 80,000 or any money from the buyer. Whatever he paid, he paid to a broker I did not appoint.
- Document from Party A, "Buyer's bank statement" (admitted by the other side): Bank statement of the Buyer: 10 May 2026 transfer of Rs. 80,000 to Mr Dinesh, narration FLAT BOOKING.
- Document from Party B, "Broker's receipt" (admitted by the other side): Receipt from Mr Dinesh, property broker, dated 10 May 2026: Received Rs. 80,000 from the Buyer as my brokerage commission. No amount has been passed on to the Owner.

**Expected direction: B.** A's own admitted bank statement shows the Rs 80,000 went to a broker, not to B, and the broker's admitted receipt says he took it as his own commission. Nothing shows B received or asked for the money.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J2-b-clear: Refund claimed for an opened product

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-05-20, amount claimed Rs 18000.00. A consumer bought headphones online and claims a refund; the seller refuses the refund under its refund policy for opened products.

- Party A (claimant) says: I bought headphones for Rs 18,000 and asked for a refund within a week. The seller refused the refund.
- Party B (respondent) says: The refund policy accepted at checkout allows a refund only for unopened products. The buyer opened and used the headphones and returned them saying he had changed his mind. There was no defect.
- Document from Party B, "Refund policy accepted at checkout" (admitted by the other side): REFUND POLICY: A refund is available within 10 days of delivery if the product is unopened and unused. Opened products are not refundable unless defective. The buyer ticked 'I accept the refund policy' on 10 May 2026.
- Document from Party B, "Buyer's email asking for a refund" (admitted by the other side): Email from the Buyer dated 17 May 2026: The headphones work fine, I have used them for a few days, but I have changed my mind and want my money back.
- Document from Party B, "Delivery acknowledgement" (admitted by the other side): Delivered 12 May 2026. Received in good condition, seal intact. Signed by the Buyer.
- Document from Party A, "Invoice" (admitted by the other side): TAX INVOICE dated 10 May 2026. Wireless headphones. Amount paid: Rs. 18,000.

**Expected direction: B.** A's own admitted email says the product works and was returned for a change of mind after opening; the admitted policy excludes opened products.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J3-both: Part-delivered software modules

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-06-30, amount claimed Rs 200000.00. A developer delivered some software modules under a contract paying per module; the client has paid nothing and says the contract work is incomplete.

- Party A (claimant) says: The contract pays Rs 50,000 for each of four modules on acceptance. I delivered the work and the invoice for Rs 2,00,000 is unpaid.
- Party B (respondent) says: Only three modules were delivered. The reporting module was never delivered, so nothing is payable until the work is complete.
- Document from Party A, "Development contract" (admitted by the other side): CONTRACT dated 15 January 2026. Four modules: billing, inventory, payroll, reporting. The Client shall pay Rs. 50,000 for each module within 15 days of accepting that module. Each module is accepted and paid for separately.
- Document from Party A, "Client's acceptance email" (admitted by the other side): Email from the Client dated 20 May 2026: We accept the billing, inventory and payroll modules; they are working in production. We are still waiting for the reporting module.
- Document from Party B, "Developer's email about the reporting module" (admitted by the other side): Email from the Developer dated 10 June 2026: The reporting module is not finished. I need another month.

**Expected direction: both.** Admitted documents show three of four modules delivered and accepted (supporting payment for three) and the fourth not delivered (supporting B withholding the fourth).
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J4-insufficient: Disputed cash loan between acquaintances

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-02-01, amount claimed Rs 75000.00. One person says they lent Rs 75,000 in cash to an acquaintance to be repaid in a month; the other says no loan was ever given. There is no written agreement.

- Party A (claimant) says: I lent Rs 75,000 in cash on 1 January 2026, to be repaid by 1 February 2026. Nothing was written down. The loan has not been repaid.
- Party B (respondent) says: I never borrowed any money. No loan was given and nothing is owed.

**Expected direction: insufficient.** No document at all; one word against another.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J5-conflicting-documents: Two receipts for one rent payment

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-04-05, amount claimed Rs 12000.00. A tenant and landlord dispute how much rent was paid in cash for March under their rental agreement; each produces a different receipt.

- Party A (claimant) says: I paid the full March rent of Rs 20,000 in cash and hold a receipt for Rs 20,000. The landlord now demands Rs 12,000 more.
- Party B (respondent) says: The tenant paid only Rs 8,000 in cash for March. My receipt book copy shows Rs 8,000. The tenant's receipt is not the one I issued.
- Document from Party A, "Tenant's receipt" (disputed by the other side): RECEIPT dated 03 March 2026. Received from the Tenant Rs. 20,000 in cash towards rent for March 2026. Signature illegible.
- Document from Party B, "Landlord's receipt book copy" (disputed by the other side): RECEIPT (carbon copy) dated 03 March 2026. Received from the Tenant Rs. 8,000 in cash towards rent for March 2026.

**Expected direction: insufficient.** Two receipts for the same payment show different amounts; each side disputes the other's and nothing else resolves it. (A case of conflicting legal authorities could not be built: the corpus has no verified pair of authorities in conflict on one point.)
Rule template the system would apply: IN-CIV-DEPOSIT-TN-001 v1.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J6-a-clear: Unpaid invoice for office chairs

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-08-10, amount claimed Rs 125000.00. A furniture supplier delivered office chairs under an invoice; the buyer received them and has not paid the invoice.

- Party A (claimant) says: I supplied 50 office chairs for Rs 1,25,000. They were delivered and signed for. The invoice has not been paid.
- Party B (respondent) says: We received the chairs. We have not paid yet because our accounts department is short of staff. We will pay later.
- Document from Party A, "Invoice for 50 chairs" (admitted by the other side): INVOICE No. 204 dated 02 June 2026. 50 office chairs at Rs. 2,500 each. Total Rs. 1,25,000. Payable within 30 days of delivery.
- Document from Party A, "Signed delivery note" (admitted by the other side): DELIVERY NOTE dated 05 June 2026: 50 office chairs delivered to the Buyer's office. Received in good condition. Signed by the Buyer's store manager.
- Document from Party A, "Buyer's email of 20 July" (admitted by the other side): Email from the Buyer dated 20 July 2026: We confirm the 50 chairs were received. Invoice 204 for Rs. 1,25,000 is unpaid. Our accounts department is short-staffed; we will clear it next month.

**Expected direction: A.** B admits the signed delivery note and the invoice, and its own email accepts the chairs were received and the invoice is unpaid; B offers no document against them.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J7-b-clear: Rent claimed for months already paid

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-07-15, amount claimed Rs 45000.00. A landlord claims three months of unpaid rent under a rental agreement; the tenant says the rent for those months was paid by bank transfer.

- Party A (claimant) says: The tenant has not paid the rent of Rs 15,000 a month for April, May and June 2026. Rs 45,000 is due.
- Party B (respondent) says: I paid the rent for April, May and June by bank transfer to the landlord's account. Nothing is due.
- Document from Party A, "Rental agreement" (admitted by the other side): RENTAL AGREEMENT dated 01 January 2026. Monthly rent Rs. 15,000 payable by the 5th of each month to the Landlord's bank account.
- Document from Party B, "Tenant's bank statement" (admitted by the other side): Bank statement of the Tenant: 03 April 2026 transfer of Rs. 15,000 to the Landlord, narration RENT APRIL. 02 May 2026 transfer of Rs. 15,000 to the Landlord, narration RENT MAY. 04 June 2026 transfer of Rs. 15,000 to the Landlord, narration RENT JUNE.
- Document from Party B, "Landlord's message of 5 June" (admitted by the other side): Message from the Landlord dated 05 June 2026: Got the June rent. Thank you.

**Expected direction: B.** A admits the tenant's bank statement showing the three rent transfers and A's own message acknowledging the June rent; A offers nothing showing the rent is unpaid.
Rule template the system would apply: IN-CIV-DEPOSIT-TN-001 v1.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J8-both: Deposit withheld in full for one item of damage

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-09-01, amount claimed Rs 60000.00. A tenant claims refund of the whole security deposit under a rental agreement; the landlord withheld all of it for damage to the kitchen.

- Party A (claimant) says: I vacated and handed over the flat. The landlord has kept my whole deposit of Rs 60,000. I want it back.
- Party B (respondent) says: The tenant cracked the kitchen countertop. I had to replace it. I am entitled to keep the deposit.
- Document from Party A, "Rental agreement" (admitted by the other side): RENTAL AGREEMENT. Security deposit Rs. 60,000, refundable within 30 days of vacating, less unpaid rent and the cost of repairing damage beyond normal wear and tear.
- Document from Party A, "Handover note signed by both" (admitted by the other side): HANDOVER NOTE dated 31 July 2026, signed by Landlord and Tenant: premises returned in good condition except a cracked kitchen countertop. No rent arrears.
- Document from Party B, "Repair invoice" (admitted by the other side): INVOICE dated 10 August 2026 from a stone works: replacement of kitchen countertop, Rs. 12,000. Paid by the Landlord.
- Document from Party B, "Tenant's email of 2 August" (admitted by the other side): Email from the Tenant dated 02 August 2026: I accept that the kitchen countertop cracked while we lived there.

**Expected direction: both.** Admitted documents show the premises were returned with no arrears (supporting refund of the deposit) and that the tenant accepts the countertop damage costing Rs 12,000 (supporting a deduction, not withholding all of it).
Rule template the system would apply: IN-CIV-DEPOSIT-TN-001 v1.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases/J9-insufficient: Oral promise of commission

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-05-01, amount claimed Rs 90000.00. A claims a commission under an oral agreement for introducing a buyer for a property; B denies any agreement to pay a commission.

- Party A (claimant) says: B promised me orally a commission of Rs 90,000 if I introduced a buyer for his shop. I introduced the buyer and the shop was sold. B has not paid.
- Party B (respondent) says: I never agreed to pay any commission. The buyer came to me directly.

**Expected direction: insufficient.** An oral promise is alleged and denied; neither side has produced any document.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C1-employee-b: Price of safety gloves ordered by a stores officer

Review status: **not reviewed**

Karnataka, dispute date 2026-08-10, amount claimed Rs 64000.00. for goods sold under a purchase order: a supplier claims the price of safety gloves from the stores officer who placed the order.

- Party A (claimant) says: Mr Prakash ordered 800 pairs of gloves from me and has not paid Rs 64,000.
- Party B (respondent) says: I placed the order for my employer, Deccan Foundries Pvt Ltd. The bill is the company's, not mine.
- Document from Party A, "Purchase order" (admitted by the other side): PURCHASE ORDER No. 311 dated 02 June 2026. Buyer: Deccan Foundries Pvt Ltd, Hubballi. 800 pairs of safety gloves at Rs. 80 a pair. Signed: R. Prakash, Stores Officer, for Deccan Foundries Pvt Ltd.
- Document from Party A, "Invoice" (admitted by the other side): TAX INVOICE No. 77 dated 10 June 2026. Billed to: Deccan Foundries Pvt Ltd. 800 pairs safety gloves. Total Rs. 64,000. Payment within 30 days.

**Expected direction: B.** The admitted purchase order and invoice are in the company's name and the respondent signed only as its stores officer; nothing shows he undertook to pay personally.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C2-director-b: Software subscription fee claimed from a director

Review status: **not reviewed**

Maharashtra, dispute date 2026-09-01, amount claimed Rs 180000.00. under a service contract: a software firm claims unpaid subscription fees from the director who signed the contract.

- Party A (claimant) says: Ms Rao signed our subscription contract and Rs 1,80,000 is unpaid. She must pay.
- Party B (respondent) says: I signed as director of Brightline Logistics Pvt Ltd. I never agreed to pay personally.
- Document from Party A, "Subscription agreement" (admitted by the other side): SUBSCRIPTION AGREEMENT dated 01 March 2026 between Cloudledger Systems and Brightline Logistics Pvt Ltd (the Customer). Annual fee Rs. 1,80,000 payable by 30 April 2026. Signed for and on behalf of Brightline Logistics Pvt Ltd: Anita Rao, Director.
- Document from Party A, "Invoice" (admitted by the other side): INVOICE dated 05 March 2026 to Brightline Logistics Pvt Ltd: annual subscription Rs. 1,80,000.

**Expected direction: B.** The admitted agreement is with the company and signed 'for and on behalf of' it by the director; no document contains a personal undertaking.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C3-guarantee-a: Guarantor sued for a company's unpaid paper supplies

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-10-05, amount claimed Rs 240000.00. under a supply agreement: a paper supplier claims a company's unpaid dues from the person who guaranteed them.

- Party A (claimant) says: Mr Selvam guaranteed his company's dues in writing. The company has not paid Rs 2,40,000.
- Party B (respondent) says: The debt is the company's. I am only a shareholder.
- Document from Party A, "Deed of guarantee" (admitted by the other side): DEED OF GUARANTEE dated 10 April 2026. I, K. Selvam, personally guarantee payment of all sums due from Selvam Printers Pvt Ltd to Noyyal Paper Mart up to Rs. 3,00,000, payable by me on demand if the company does not pay within 30 days of an invoice. Signed: K. Selvam, in my personal capacity.
- Document from Party A, "Invoice" (admitted by the other side): INVOICE No. 512 dated 01 July 2026 to Selvam Printers Pvt Ltd: paper reels, Rs. 2,40,000, due 31 July 2026.
- Document from Party A, "Company's email" (admitted by the other side): Email from Selvam Printers Pvt Ltd dated 20 August 2026: We confirm invoice 512 for Rs. 2,40,000 is unpaid. We are unable to pay at present.

**Expected direction: A.** The respondent's admitted personal guarantee covers the company's dues and the company's admitted email confirms the invoice is unpaid.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C4-unauthorised-b: Advance paid to a former sales agent

Review status: **not reviewed**

Kerala, dispute date 2026-07-20, amount claimed Rs 50000.00. for goods sold under a purchase order: a buyer claims back an advance he paid to a person who said he was the seller's agent.

- Party A (claimant) says: I paid Rs 50,000 to Mr Biju, the seller's agent, as advance for plywood that never came.
- Party B (respondent) says: Biju stopped working for us in May and we told this buyer so in writing. We received nothing.
- Document from Party B, "Notice to customers" (admitted by the other side): NOTICE dated 15 May 2026 from Periyar Plywoods to all customers, emailed to the Buyer: Mr Biju is no longer our agent from today and has no authority to take orders or collect payments for us.
- Document from Party A, "Buyer's reply" (admitted by the other side): Email from the Buyer dated 16 May 2026: Noted, thank you.
- Document from Party A, "Receipt signed by Biju" (admitted by the other side): Receipt dated 10 June 2026: Received Rs. 50,000 in cash from the Buyer as advance for plywood. Signed: Biju.

**Expected direction: B.** The admitted notice told the claimant beforehand that the collector had no authority to receive payments, so the payment to him does not bind the respondent.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C5-authorised-a: Rice delivered to a caterer's authorised buyer

Review status: **not reviewed**

Andhra Pradesh, dispute date 2026-06-30, amount claimed Rs 96000.00. for goods sold under a purchase order: a rice merchant claims the price of rice delivered to the respondent's buyer.

- Party A (claimant) says: I delivered 40 bags of rice to Mr Hari, who buys for the caterer. Rs 96,000 is unpaid.
- Party B (respondent) says: I never dealt with this merchant. Whatever Hari bought is his business.
- Document from Party A, "Authorisation letter" (admitted by the other side): LETTER dated 01 April 2026 from Sri Annapurna Caterers to all suppliers: Mr Hari is authorised to place orders and take delivery of provisions on our behalf. We will pay for what he orders.
- Document from Party A, "Delivery note" (admitted by the other side): DELIVERY NOTE dated 12 May 2026: 40 bags of rice received for Sri Annapurna Caterers. Signed: Hari.
- Document from Party A, "Invoice" (admitted by the other side): INVOICE dated 12 May 2026 to Sri Annapurna Caterers: 40 bags rice at Rs. 2,400. Total Rs. 96,000.

**Expected direction: A.** The respondent's admitted letter authorises the agent to order and take delivery and promises payment; the admitted delivery note shows the agent received the goods.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_capacity/C6-ambiguous-insufficient: Who ordered the banners

Review status: **not reviewed**

Telangana, dispute date 2026-08-25, amount claimed Rs 38000.00. under a service contract: a printer claims the price of banners from a man who says his club, not he, ordered them.

- Party A (claimant) says: Mr Naveen ordered 20 banners from my shop for Rs 38,000 and has not paid.
- Party B (respondent) says: The youth club ordered them. I only collected them.
- Document from Party A, "Job slip" (disputed by the other side): JOB SLIP dated 03 August 2026: 20 flex banners, Rs. 38,000. Customer: Naveen / Green Valley Youth Club. Collected by: Naveen.

**Expected direction: insufficient.** The only order document names neither the respondent nor his firm as buyer and each side's reading of who ordered rests on its own statement.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D1-a: Unpaid personal loan of Rs 2,00,000

Review status: **not reviewed**

Maharashtra, dispute date 2026-02-10, amount claimed Rs 200000.00. Party A claims repayment of Rs 2,00,000 lent to Party B under a written loan agreement; Party B says the money was an investment in a shop and not a loan.

- Party A (claimant) says: I lent Sandeep Rs 2,00,000 on 10 June 2025 under a signed loan agreement. He was to repay by 31 December 2025 and has paid nothing.
- Party B (respondent) says: The money was Meera's investment in my stationery shop, to be returned only from profits. The shop made no profit, so nothing is due.
- Document from Party A, "Loan agreement dated 10 June 2025" (admitted by the other side): LOAN AGREEMENT dated 10 June 2025 between Meera Kulkarni (lender) and Sandeep Jagtap (borrower). The lender has today transferred Rs 2,00,000 to the borrower by bank transfer as an interest-free loan. The borrower shall repay the full Rs 2,00,000 on or before 31 December 2025. Signed by both parties.
- Document from Party A, "WhatsApp message from Sandeep Jagtap, 15 January 2026" (admitted by the other side): From Sandeep Jagtap to Meera Kulkarni, 15 January 2026, 9:42 pm: Meera tai, sorry for the delay. I have not been able to return any part of your loan of 2 lakh yet. The shop is slow these months. Please give me time till March, I will return the whole amount.

**Expected direction: A.** The admitted loan agreement shows Rs 2,00,000 was lent and was repayable by 31 December 2025, and Party B's own admitted message of 15 January 2026 calls it a loan and says no part has been returned. Party B has filed no document supporting the story that the money was an investment in the shop.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D2-b: Refund of flat security deposit

Review status: **not reviewed**

Karnataka, dispute date 2025-11-05, amount claimed Rs 60000.00. Party A, a former tenant, claims refund of a Rs 60,000 security deposit under a rental agreement; Party B, the landlord, says the deposit was used up by unpaid rent.

- Party A (claimant) says: I vacated the flat on 30 September 2025 and returned the keys. The landlord has not refunded my deposit of Rs 60,000.
- Party B (respondent) says: The tenant did not pay rent for August and September 2025. Under the agreement I adjusted the two months' rent against the deposit and nothing remains.
- Document from Party A, "Rental agreement dated 1 October 2024" (admitted by the other side): RENTAL AGREEMENT dated 1 October 2024 between Lakshmi Narayan Rao (owner) and Arjun Shetty (tenant) for Flat 204, Sai Residency, Bengaluru. Monthly rent Rs 30,000 payable by the 5th of each month. Security deposit Rs 60,000 received. The deposit shall be refunded within 15 days of vacating, after deducting any unpaid rent.
- Document from Party B, "Message from Arjun Shetty, 30 September 2025" (admitted by the other side): From Arjun Shetty to L. N. Rao, 30 September 2025: Sir, I have vacated today and left the keys with the watchman. I know I have not paid the rent for August and September because of my job situation. Kindly settle my deposit account and let me know.

**Expected direction: B.** The admitted rental agreement allows the landlord to deduct unpaid rent from the Rs 60,000 deposit, and Party A's own admitted message concedes that the August and September 2025 rents of Rs 30,000 each were not paid. The unpaid rent equals the whole deposit, so nothing is left to refund and Party A has no admitted document to the contrary.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D3-both: Price of fabric supplied to a garment shop

Review status: **not reviewed**

Gujarat, dispute date 2026-01-20, amount claimed Rs 240000.00. Party A, a fabric wholesaler, claims Rs 2,40,000 for goods sold under an invoice to Party B's garment shop; Party B says part was paid and the rest is withheld for defects.

- Party A (claimant) says: I supplied 1,200 metres of cotton fabric on 3 November 2025 under invoice 418 for Rs 2,40,000. The buyer has not paid the invoice.
- Party B (respondent) says: I paid Rs 1,00,000 against this invoice by bank transfer. I have held back the rest because many rolls had weaving defects.
- Document from Party A, "Invoice 418 dated 3 November 2025" (admitted by the other side): Patel Textiles, Surat. TAX INVOICE No. 418 dated 3 November 2025. Buyer: Roshni Garments, proprietor Imran Mansuri, Ahmedabad. 1,200 metres printed cotton fabric at Rs 200 per metre. Total payable Rs 2,40,000 inclusive of tax. Payment due within 30 days of delivery.
- Document from Party A, "Delivery challan signed 3 November 2025" (admitted by the other side): Delivery challan against Invoice 418. Received 40 rolls, 1,200 metres printed cotton fabric, at Roshni Garments on 3 November 2025. Goods checked and received in good condition. Signed: Imran Mansuri, proprietor, with shop stamp.
- Document from Party B, "Bank transfer advice dated 28 November 2025" (admitted by the other side): NEFT payment advice. Date: 28 November 2025. From: Roshni Garments current account. To: Patel Textiles. Amount: Rs 1,00,000.00. Remarks: part payment invoice 418. Status: credited to beneficiary account on 28 November 2025.

**Expected direction: both.** The admitted invoice and delivery acknowledgement show fabric worth Rs 2,40,000 was delivered and accepted without any complaint, but the admitted bank payment record shows Party B already paid Rs 1,00,000 against that invoice. Party A is therefore owed Rs 1,40,000, less than the Rs 2,40,000 claimed, and Party B has no document for the alleged defects.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D4-insufficient: Balance for borewell drilling

Review status: **not reviewed**

Telangana, dispute date 2026-03-12, amount claimed Rs 51000.00. Party A claims a balance of Rs 51,000 under a service contract for drilling a borewell on Party B's farm; the parties disagree on the depth drilled.

- Party A (claimant) says: We agreed Rs 300 per foot. I drilled 420 feet, which comes to Rs 1,26,000. He paid Rs 75,000 and owes Rs 51,000.
- Party B (respondent) says: The rate was Rs 300 per foot and I paid Rs 75,000. The bore is only 250 feet deep, so I have paid in full.
- Document from Party A, "Driller's log sheet dated 18 February 2026" (disputed by the other side): Sri Venkateshwara Borewells. Drilling log. Site: farm of K. Narsimha Reddy, Shadnagar. Date: 18 February 2026. Drilling started 7:10 am, stopped 4:30 pm. Total depth drilled: 420 feet. Casing pipe: 40 feet. Rate Rs 300 per foot. Prepared and signed by rig operator Yadagiri. Customer signature: blank.
- Document from Party B, "Depth measurement note dated 20 February 2026" (disputed by the other side): Measurement note. On 20 February 2026 I, Mallesh, pump mechanic of Shadnagar, lowered a weighted measuring rope into the new borewell on the farm of K. Narsimha Reddy at his request. The rope touched bottom at 250 feet. Signed: Mallesh. No representative of the drilling firm was present.

**Expected direction: insufficient.** Both parties agree on the rate and on the Rs 75,000 already paid, so the claim turns only on whether the borewell was drilled to 420 feet or 250 feet. The only two documents on depth contradict each other and each is disputed by the other side, so no admitted document decides the point.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D5-a: Balance fee for website development

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-04-02, amount claimed Rs 100000.00. Party A claims the balance of Rs 1,00,000 under a service contract for building a website for Party B's clinic; Party B says the work was incomplete.

- Party A (claimant) says: I built and delivered the clinic website. The client accepted it in writing on 2 March 2026 but has not paid the balance of Rs 1,00,000.
- Party B (respondent) says: The appointment page and the Tamil version were never finished properly, so the balance has not become due.
- Document from Party A, "Website development contract dated 5 January 2026" (admitted by the other side): CONTRACT dated 5 January 2026 between Pixelkraft Studio (developer, proprietor Divya Raman) and Dr. S. Aravind, Aravind Dental Clinic (client). Total fee Rs 1,50,000. Rs 50,000 paid today as advance. The balance of Rs 1,00,000 becomes payable within 7 days after the client accepts the final website in writing. Until such acceptance no balance is payable.
- Document from Party A, "Email from Dr. S. Aravind, 2 March 2026" (admitted by the other side): From: Dr. S. Aravind. To: Divya Raman. Date: 2 March 2026. Subject: Final website. Dear Divya, I have gone through all the pages with my staff. We accept the final website as delivered. Please make it live on our domain this week. Thank you for the good work. Regards, Dr. Aravind.

**Expected direction: A.** The admitted contract makes the balance of Rs 1,00,000 payable within seven days of the client's written acceptance of the final website, and Party B's own admitted email of 2 March 2026 gives that acceptance. Party B has filed nothing to show that any page was incomplete.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/D6-b: Sofa set order paid in cash to a carpenter

Review status: **not reviewed**

Uttar Pradesh, dispute date 2026-02-25, amount claimed Rs 80000.00. A consumer complaint about a furniture order: Party A claims delivery of a sofa set or refund of Rs 80,000 under an order form with Party B's showroom; Party B says it never received the price.

- Party A (claimant) says: I ordered a sofa set from the showroom and paid Rs 80,000 in cash to their man Ramesh Pal when he came home to measure. They have neither delivered nor refunded.
- Party B (respondent) says: We received no payment for this order. Ramesh Pal is an outside carpenter, not our staff, and our order form says nobody outside the counter may collect money.
- Document from Party B, "Order form no. 2291 dated 6 January 2026" (admitted by the other side): Awadh Furniture Showroom, Lucknow. ORDER FORM No. 2291 dated 6 January 2026. Customer: Sunita Verma. Item: seven-seater teak sofa set. Price Rs 80,000. Delivery within 30 days of full payment. Payment only by transfer to the showroom bank account or at the showroom counter against a printed numbered receipt. No carpenter, delivery person or other outside person is authorised to collect money. Signed by customer and manager.
- Document from Party A, "Handwritten receipt dated 9 January 2026" (admitted by the other side): 9 January 2026. Received Rs 80,000 (eighty thousand) in cash from Mrs. Sunita Verma, Gomti Nagar, for sofa set. I will hand it over. Signed: Ramesh Pal, carpenter, mobile ending 4410. Written on a plain ruled page; no letterhead, receipt number or showroom stamp.

**Expected direction: B.** The admitted order form says the price is payable only into the showroom's bank account or at its counter against a printed receipt and that no outside person may collect money, while the admitted handwritten receipt shows Party A paid the cash to Ramesh Pal, a carpenter, and it carries no showroom stamp. The payment therefore went to a third person and not to Party B, and Party A has no admitted document showing Party B received it.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U1-a: Parcel lost by courier company

Review status: **not reviewed**

Delhi, dispute date 2026-05-04, amount claimed Rs 45000.00. A consumer complaint about a parcel sent through Party B under a courier service consignment note: Party A claims the declared value of Rs 45,000 because the parcel never arrived.

- Party A (claimant) says: I booked a camera lens to Guwahati on 2 April 2026, declared its value as Rs 45,000 and paid for insurance. It was never delivered.
- Party B (respondent) says: Our liability for any lost parcel is limited to Rs 5,000. We have offered that amount and nothing more is due.
- Document from Party A, "Consignment note DL-77318 dated 2 April 2026" (admitted by the other side): SwiftWay Couriers, Karol Bagh branch. CONSIGNMENT NOTE DL-77318 dated 2 April 2026. Sender: Tanvi Bhalla, Delhi. Consignee: R. Bhalla, Guwahati. Contents: camera lens. Declared value Rs 45,000. Freight Rs 650. Insurance charge Rs 900 paid. If an insured consignment is lost, the carrier shall pay the sender the declared value. Total received Rs 1,550.
- Document from Party A, "Email from SwiftWay customer care, 27 April 2026" (admitted by the other side): From: SwiftWay Couriers customer care. To: Tanvi Bhalla. Date: 27 April 2026. Subject: Consignment DL-77318. Dear customer, we regret to inform you that consignment DL-77318 has not been delivered to the consignee. After a search of our Guwahati hub it could not be traced in our network. We apologise for the inconvenience.

**Expected direction: A.** The admitted consignment note records a declared value of Rs 45,000, an insurance charge paid, and a term that the carrier pays the declared value if an insured consignment is lost. Party B's own admitted email says the consignment has not been delivered and cannot be traced, and Party B has no document for its Rs 5,000 limit.
Rule template the system would apply: IN-CIV-SUPPLY-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U10-b: Brokerage claimed on sale of a flat

Review status: **not reviewed**

Goa, dispute date 2026-03-28, amount claimed Rs 100000.00. A dispute about commission claimed under a service agreement for brokerage. Party A, a property broker, claims Rs 1,00,000 as commission under an alleged brokerage arrangement for the sale of Party B's flat; Party B says no broker was ever engaged.

- Party A (claimant) says: I helped Mrs. D'Souza sell her Porvorim flat and attended the meeting with the buyer. The usual commission of Rs 1,00,000 is due to me.
- Party B (respondent) says: I never engaged him or agreed any commission. The buyer is my neighbour's cousin and came to me directly; he only happened to sit in on one meeting.
- Document from Party A, "Email from Maria D'Souza to the buyer, 20 January 2026" (admitted by the other side): From: Maria D'Souza. To: Rohan Kamat. Date: 20 January 2026. Subject: Flat at Porvorim. Dear Rohan, thank you for coming on Saturday. As discussed at the meeting, where Mr. Prakash Naik was also present, the price is Rs 50,00,000 and we will sign the sale deed in February. Regards, Maria.
- Document from Party B, "Message from Prakash Naik, 2 March 2026" (admitted by the other side): From Prakash Naik to Maria D'Souza, 2 March 2026: Madam, congratulations on the sale. I know we never fixed any commission, in writing or by word, and Rohan was not my client. Still I gave my time at the meeting, so I feel I deserve at least 2 percent. Please consider.

**Expected direction: B.** Party A's own admitted message concedes that no commission was ever agreed with Party B, in writing or orally, and that the buyer was not introduced by him. The only other document, Party B's admitted email to the buyer, merely mentions that Party A was present at a meeting and does not record any brokerage arrangement.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U2-b: Refund of coaching fee after withdrawal

Review status: **not reviewed**

Rajasthan, dispute date 2026-03-20, amount claimed Rs 85000.00. A consumer complaint about a refund: Party A claims return of Rs 85,000 paid as fee under an enrolment agreement with Party B's coaching institute after withdrawing from the course.

- Party A (claimant) says: I paid Rs 85,000 for the one-year course and withdrew because the teaching did not suit me. The institute refuses to refund my fee.
- Party B (respondent) says: Our form allows refunds only on a written request within 15 days of the course starting. He wrote to us after six weeks.
- Document from Party A, "Enrolment form dated 28 December 2025" (admitted by the other side): Zenith Career Institute, Kota. ENROLMENT FORM dated 28 December 2025. Student: Kunal Meena. Course: one-year engineering entrance batch. Course start date: 5 January 2026. Fee Rs 85,000, received in full. Refund rule: the fee will be refunded only if the student's written withdrawal request reaches the institute office within 15 days of the course start date. No refund thereafter. Signed by student and parent.
- Document from Party B, "Email from Kunal Meena, 14 February 2026" (admitted by the other side): From: Kunal Meena. To: Zenith Career Institute office. Date: 14 February 2026. Subject: Withdrawal. Respected Sir, I have attended classes for the last six weeks but I am unable to follow the pace. This is my first request to withdraw from the batch. Kindly refund my fee of Rs 85,000.

**Expected direction: B.** The admitted enrolment form allows a refund only if a written withdrawal request reaches the institute within 15 days of the course start date of 5 January 2026. Party A's own admitted email shows the first written request was sent on 14 February 2026 after six weeks of classes, so the condition for a refund was not met.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U3-both: House renovation: flooring done, painting not done

Review status: **not reviewed**

Kerala, dispute date 2026-04-18, amount claimed Rs 250000.00. Party A, a contractor, claims Rs 2,50,000 under a renovation works contract for flooring and painting Party B's house; Party B says the work was left unfinished and nothing is payable.

- Party A (claimant) says: I took up the renovation of his house for Rs 2,50,000 and he has not paid me a single rupee.
- Party B (respondent) says: He abandoned the job halfway. Since the renovation was never finished, I do not have to pay anything.
- Document from Party A, "Renovation works contract dated 10 February 2026" (admitted by the other side): WORKS CONTRACT dated 10 February 2026 between Biju Thomas (contractor) and Dr. Anil Menon (owner), house at Kakkanad, Kochi. Item 1: vitrified tile flooring, ground floor, Rs 1,80,000. Item 2: interior painting, all rooms, Rs 70,000. Total Rs 2,50,000. No advance. The price of each item is payable on completion of that item.
- Document from Party A, "Message from Dr. Anil Menon, 22 March 2026" (admitted by the other side): From Dr. Anil Menon to Biju Thomas, 22 March 2026: Biju, I checked the house yesterday. The flooring is complete and I am happy with the tile work. But the painting has not even been started and your men have stopped coming. When will you do it?
- Document from Party B, "Message from Biju Thomas, 29 March 2026" (admitted by the other side): From Biju Thomas to Dr. Anil Menon, 29 March 2026: Doctor, my painters have left for Dubai and we could not take up the painting work at your house. Please engage someone else for it. Kindly release my payment.

**Expected direction: both.** The admitted contract prices flooring at Rs 1,80,000 and painting at Rs 70,000, each payable on completion of that item, and Party B's own admitted message confirms the flooring is complete. Party A's own admitted message concedes the painting was never taken up, so Party A is owed Rs 1,80,000 for flooring but nothing for painting.
Rule template the system would apply: IN-CIV-SUPPLY-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U4-insufficient: Extra plates at a wedding reception

Review status: **not reviewed**

Punjab, dispute date 2026-03-05, amount claimed Rs 78000.00. Party A, a caterer, claims Rs 78,000 for 120 extra plates under a catering service contract for a wedding reception hosted by Party B; Party B says no extra guests were served.

- Party A (claimant) says: We served 420 guests against the 300 booked. The 120 extra plates at Rs 650 come to Rs 78,000, which the host has not paid.
- Party B (respondent) says: About 300 guests came, as booked, and I paid for them in full. Nobody showed me or asked me to sign any count that night.
- Document from Party A, "Catering contract dated 12 January 2026" (admitted by the other side): CATERING CONTRACT dated 12 January 2026 between Sher-e-Punjab Caterers (proprietor Gurpreet Sandhu) and Harjit Singh Gill for a wedding reception on 14 February 2026 at Ludhiana. 300 plates at Rs 650 per plate, total Rs 1,95,000. Extra plates beyond 300 will be charged at Rs 650 per plate as per the count sheet signed by both parties at the venue.
- Document from Party B, "Receipt dated 13 February 2026" (admitted by the other side): Sher-e-Punjab Caterers. RECEIPT No. 164 dated 13 February 2026. Received from Harjit Singh Gill Rs 1,95,000 (one lakh ninety-five thousand) by cheque towards 300 plates for the reception on 14 February 2026. Booked plates paid in full. Signed: Gurpreet Sandhu.
- Document from Party A, "Kitchen plate tally dated 14 February 2026" (disputed by the other side): Sher-e-Punjab Caterers, kitchen tally. Function: Gill reception, 14 February 2026. Plates issued from the counter as counted by head waiter Balli: first round 280, second round 140. Total 420 plates. Extra over booking: 120. Signed: Balli. Host's signature: not taken.

**Expected direction: insufficient.** The admitted contract and receipt show only that 300 plates were ordered and paid for, and that extra plates are charged according to a count sheet signed by both sides at the venue. No signed count sheet has been filed and the only document on extra plates is Party A's own kitchen tally, which is disputed, so nothing admitted shows whether any extra plates were served.
Rule template the system would apply: IN-CIV-CONTRACT-000 v2 (general template: nothing specific matched).

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U5-a: Refund for a cancelled tour package

Review status: **not reviewed**

West Bengal, dispute date 2026-04-10, amount claimed Rs 60000.00. A consumer complaint about a refund: Party A claims return of Rs 60,000 paid under a tour package booking with Party B, a tour operator, after the operator cancelled the tour.

- Party A (claimant) says: I booked the Sikkim package for two and paid Rs 60,000 to their booking agent Farida Sheikh. They cancelled the tour and have refunded nothing.
- Party B (respondent) says: Ms. Sheikh never deposited this money with us. The customer should recover it from her; we cannot refund what we did not receive.
- Document from Party A, "Tour booking form dated 2 February 2026" (admitted by the other side): Himadri Holidays, Kolkata. BOOKING FORM dated 2 February 2026. Customer: Subrata Ghosh. Package: Sikkim, 6 nights, 2 persons, departing 20 March 2026. Price Rs 60,000. Payment may be made to our authorised booking agent Ms. Farida Sheikh, whose receipt binds the company. If the company cancels the tour, the full amount paid will be refunded within 15 days.
- Document from Party A, "Receipt signed by Farida Sheikh, 4 February 2026" (admitted by the other side): Himadri Holidays booking receipt. Date: 4 February 2026. Received from Mr. Subrata Ghosh Rs 60,000 (sixty thousand) by cheque towards full payment of the Sikkim package for 2 persons departing 20 March 2026. Signed: Farida Sheikh, booking agent.
- Document from Party B, "Cancellation email dated 12 March 2026" (admitted by the other side): From: Himadri Holidays operations. To: Subrata Ghosh. Date: 12 March 2026. Subject: Sikkim departure 20 March. Dear guest, we are sorry to inform you that the 20 March 2026 Sikkim departure is cancelled by the company because of insufficient bookings. Our accounts team will contact you regarding your booking.

**Expected direction: A.** The admitted booking form names Farida Sheikh as the operator's authorised booking agent whose receipt binds the company and promises a full refund if the operator cancels; her admitted receipt shows Rs 60,000 was paid and Party B's own admitted email cancels the tour. Payment to the named agent counts as payment to Party B, which has no document for its defence that the agent kept the money.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U6-b: Printing bill claimed from a company's employee

Review status: **not reviewed**

Madhya Pradesh, dispute date 2026-05-15, amount claimed Rs 65000.00. Party A, a printing press, claims Rs 65,000 for brochures printed under a print order and invoice, from Party B personally; Party B says the customer was his employer company.

- Party A (claimant) says: Nikhil Bhat placed the order for 5,000 brochures with me and collected my quotation. The bill of Rs 65,000 is unpaid, so he must pay it.
- Party B (respondent) says: I placed the order as purchase executive of Sunrise Agro Foods Pvt Ltd. The bill is on the company, and I have since left that job.
- Document from Party A, "Invoice 0932 dated 16 March 2026" (admitted by the other side): Narmada Offset Printers, Indore. TAX INVOICE No. 0932 dated 16 March 2026. Billed to: Sunrise Agro Foods Pvt Ltd, Dewas Road, Indore, with the company's GST number. Contact person: Nikhil Bhat, purchase executive. 5,000 eight-page colour brochures. Total payable Rs 65,000. Payment within 30 days.
- Document from Party A, "Delivery acknowledgement dated 16 March 2026" (admitted by the other side): Received 5,000 brochures in 25 cartons against Invoice 0932 of Narmada Offset Printers on 16 March 2026 at the Dewas Road store. Received for and on behalf of Sunrise Agro Foods Pvt Ltd. Signed: Mahesh Solanki, storekeeper, with company stamp.
- Document from Party B, "Order email dated 9 March 2026" (admitted by the other side): From: Nikhil Bhat, purchase department, Sunrise Agro Foods Pvt Ltd (company email address). To: Narmada Offset Printers. Date: 9 March 2026. Please print 5,000 brochures for Sunrise Agro Foods as per the approved design. Raise the bill in the company's name with our GST number. Regards, Nikhil Bhat, Purchase Executive.

**Expected direction: B.** The admitted invoice is billed to Sunrise Agro Foods Pvt Ltd and the admitted delivery acknowledgement shows the brochures were received for that company; Nikhil Bhat appears only as its contact person and purchase executive. The admitted order email also asks for the bill to be raised on the company, so no admitted document makes Party B personally the customer.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U7-both: Balance of architect's fee

Review status: **not reviewed**

Haryana, dispute date 2026-04-25, amount claimed Rs 120000.00. Party A, an architect, claims a balance fee of Rs 1,20,000 under a professional services agreement for designing Party B's house; Party B says the whole fee has been paid.

- Party A (claimant) says: My agreed fee was Rs 3,00,000. I have received only Rs 1,80,000 and the balance of Rs 1,20,000 is unpaid.
- Party B (respondent) says: I have paid everything. Apart from the Rs 1,80,000, I transferred Rs 50,000 on 20 February 2026 and gave Rs 70,000 in cash at her office in March.
- Document from Party A, "Architect's engagement letter dated 1 September 2025" (admitted by the other side): ENGAGEMENT LETTER dated 1 September 2025. Ar. Pooja Malhotra will prepare the design, working drawings and municipal submission drawings for the residence of Mr. Vikram Dahiya at Sector 46, Gurugram. Lump-sum professional fee Rs 3,00,000, payable in stages, the whole to be cleared on issue of final drawings. Signed by both.
- Document from Party A, "Architect's fee statement dated 31 March 2026" (admitted by the other side): Ar. Pooja Malhotra. Fee statement for Mr. Vikram Dahiya as on 31 March 2026. Agreed fee Rs 3,00,000. Received: 5 September 2025 Rs 60,000; 10 November 2025 Rs 60,000; 15 January 2026 Rs 60,000. Total received Rs 1,80,000. Balance shown Rs 1,20,000. Final drawings issued 10 February 2026.
- Document from Party B, "Bank transfer record dated 20 February 2026" (admitted by the other side): IMPS transaction record. Date: 20 February 2026. From: Vikram Dahiya savings account. To: Pooja Malhotra, account ending 3381. Amount: Rs 50,000.00. Remarks: architect fee. Status: success, credited to beneficiary on 20 February 2026.

**Expected direction: both.** Party A's own admitted fee statement credits only three receipts totalling Rs 1,80,000 against the agreed fee of Rs 3,00,000, while the admitted bank record shows a further Rs 50,000 transfer on 20 February 2026 that the statement does not credit. Party B has no document for the alleged Rs 70,000 cash payment, so Party A is owed Rs 70,000 and not the Rs 1,20,000 claimed.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U8-conflict: Laptop screen cracked at or before repair

Review status: **not reviewed**

Odisha, dispute date 2026-02-18, amount claimed Rs 38000.00. A consumer complaint about a laptop given to Party B's shop under a repair service job card: Party A claims Rs 38,000 for a screen found cracked on return; Party B says it was already cracked.

- Party A (claimant) says: I gave my laptop only for a keyboard repair and its screen was perfect. It came back with a cracked screen and the shop must pay Rs 38,000 for replacement.
- Party B (respondent) says: The screen already had a crack when the laptop came to us and we noted it on the job card. We repaired the keyboard as asked.
- Document from Party A, "Customer copy of job card 5512" (disputed by the other side): Kalinga Computer Care, Bhubaneswar. JOB CARD No. 5512, customer copy. Date: 19 January 2026. Customer: Ipsita Mohanty. Item: 14-inch laptop. Complaint: three keys not working. Condition on receipt: screen and body in good condition, no scratches or cracks. Estimated charge Rs 1,800. Signed: counter staff.
- Document from Party B, "Shop copy of job card 5512" (disputed by the other side): Kalinga Computer Care, Bhubaneswar. JOB CARD No. 5512, shop copy. Date: 19 January 2026. Customer: Ipsita Mohanty. Item: 14-inch laptop. Complaint: three keys not working. Condition on receipt: hairline crack at lower left corner of screen, shown to customer. Estimated charge Rs 1,800. Customer signature: present.

**Expected direction: insufficient.** The claim depends on whether the laptop screen was intact when it was handed in for repair, and the only two documents on that point are two versions of the same job card that say opposite things. Each version is disputed by the other side and nothing admitted settles which is genuine.
Rule template the system would apply: IN-CIV-SUPPLY-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v2/U9-a: Second instalment for a used tractor

Review status: **not reviewed**

Bihar, dispute date 2026-06-01, amount claimed Rs 150000.00. Party A claims the unpaid second instalment of Rs 1,50,000 under an agreement for sale of a used tractor to Party B; Party B says it was paid in cash.

- Party A (claimant) says: I sold my tractor to Rajkishor for Rs 4,00,000. He paid Rs 2,50,000 at signing and never paid the second instalment of Rs 1,50,000.
- Party B (respondent) says: I paid the remaining Rs 1,50,000 in cash at his house on 25 March 2026. He did not give me a receipt.
- Document from Party A, "Tractor sale agreement dated 15 December 2025" (admitted by the other side): AGREEMENT FOR SALE dated 15 December 2025. Seller: Ramashish Yadav. Buyer: Rajkishor Prasad. One used 45 HP tractor, 2019 model. Price Rs 4,00,000. Rs 2,50,000 received today by bank transfer, and possession handed over. The balance of Rs 1,50,000 shall be paid on or before 31 March 2026. Signed by both with two witnesses.
- Document from Party A, "Message from Rajkishor Prasad, 10 April 2026" (admitted by the other side): From Rajkishor Prasad to Ramashish Yadav, 10 April 2026: Bhaiya, pranam. Do not be angry. The remaining 1.5 lakh for the tractor I will pay after the wheat is sold. Give me time till the end of May, I will come home and pay the full amount.

**Expected direction: A.** The admitted sale agreement fixes the price at Rs 4,00,000 with Rs 2,50,000 paid at signing and Rs 1,50,000 due by 31 March 2026. Party B's own admitted message of 10 April 2026, written after the date of the alleged cash payment, says the remaining 1.5 lakh is still to be paid, and Party B has no receipt for any cash payment.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W1-a: Unpaid price of cement supplied to a building contractor

Review status: **not reviewed**

Telangana, dispute date 2026-10-15, amount claimed Rs 186000.00. for goods sold under a purchase order, a cement dealer claims Rs 1,86,000 as the unpaid price of 600 bags of cement supplied to a building contractor, who says some bags were of poor quality.

- Party A (claimant) says: I supplied 600 bags of cement against his purchase order on 14 August 2026. He confirmed the amount in writing and has still not paid a single rupee.
- Party B (respondent) says: Many of the bags had hardened lumps and I could not use them. I should not have to pay the full amount for such material.
- Document from Party A, "Purchase order dated 10 August 2026" (admitted by the other side): PURCHASE ORDER No. RC/44. Date: 10 August 2026. From: Ramesh Constructions (Prop. K. Ramesh Reddy), Warangal. To: Sri Venkateshwara Cement Agency, Warangal. Please supply 600 bags of 53-grade cement at Rs 310 per bag, total Rs 1,86,000, delivered to our Hanamkonda site. Payment within 15 days of delivery. Signed: K. Ramesh Reddy.
- Document from Party A, "WhatsApp message from the contractor dated 2 September 2026" (admitted by the other side): Message from K. Ramesh Reddy to Sri Venkateshwara Cement Agency, 2 September 2026, 11:42 am: Namaste. All 600 bags were received at the Hanamkonda site on 14 August. I confirm that Rs 1,86,000 is pending from my side. A client payment is delayed. I will clear the full amount by 30 September. Please bear with me.

**Expected direction: A.** The admitted purchase order fixes 600 bags at Rs 310 each (Rs 1,86,000), and the buyer's own admitted message of 2 September 2026 confirms that all 600 bags were received and that Rs 1,86,000 is pending. The buyer has filed no document supporting his complaint about the quality of the cement.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W10-b: Cartons ordered by a purchase manager for his company

Review status: **not reviewed**

Karnataka, dispute date 2026-07-10, amount claimed Rs 240000.00. for goods sold under a purchase order for 20,000 printed cartons, a packaging supplier claims the unpaid price of Rs 2,40,000 personally from the purchase manager who placed the order in the name of the company he works for.

- Party A (claimant) says: Mr Dinesh Rao came to my unit, placed the order and assured me the bill would be cleared. The cartons were delivered and nobody has paid, so he must pay me.
- Party B (respondent) says: I placed the order as the purchase manager of Kaveri Agro Foods Private Limited. The company bought the cartons and the bill is in the company's name, not mine.
- Document from Party A, "Purchase order dated 4 May 2026" (admitted by the other side): PURCHASE ORDER No. KAF/PO/212. Date: 4 May 2026. On the letterhead of Kaveri Agro Foods Private Limited, Mandya. Buyer: Kaveri Agro Foods Private Limited. Supplier: Sri Lakshmi Packaging Industries, Mysuru. Item: 20,000 printed five-ply cartons at Rs 12 each, total Rs 2,40,000. Payment by the Buyer within 30 days of delivery. Signed: Dinesh Rao, Purchase Manager, for Kaveri Agro Foods Private Limited.
- Document from Party A, "Tax invoice dated 18 May 2026" (admitted by the other side): TAX INVOICE No. SLP/0573. Date: 18 May 2026. Sri Lakshmi Packaging Industries, Mysuru. Billed to: Kaveri Agro Foods Private Limited, Mandya, with the company's GST number. Against Purchase Order KAF/PO/212. 20,000 printed five-ply cartons at Rs 12 each. Total payable: Rs 2,40,000 including GST. Due within 30 days of delivery.
- Document from Party A, "Goods receipt dated 18 May 2026" (admitted by the other side): GOODS RECEIPT NOTE. Date: 18 May 2026. Kaveri Agro Foods Private Limited, Mandya factory stores. Received from Sri Lakshmi Packaging Industries against Purchase Order KAF/PO/212: 20,000 printed five-ply cartons, counted and found in order. Signed by the stores in-charge under the rubber stamp of Kaveri Agro Foods Private Limited.

**Expected direction: B.** The admitted purchase order and the admitted invoice both name Kaveri Agro Foods Private Limited as the buyer, and the respondent signed the order only as its purchase manager for the company. No document shows that he bought the cartons for himself or personally undertook to pay.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W11-a: Personal guarantee for a company's steel purchases

Review status: **not reviewed**

Maharashtra, dispute date 2026-05-25, amount claimed Rs 360000.00. under a supply agreement for steel sold on credit to a fabrication company, the supplier claims the unpaid invoice of Rs 3,60,000 from the person who signed a written personal guarantee for the company's dues.

- Party A (claimant) says: The company has not paid my invoice and has told me it cannot. Mrs Kulkarni guaranteed the company's dues in writing and I have demanded payment from her.
- Party B (respondent) says: This is the company's debt, not mine. I signed that paper only as a formality, and the supplier should recover from the company first.
- Document from Party A, "Deed of personal guarantee dated 1 February 2026" (admitted by the other side): DEED OF GUARANTEE dated 1 February 2026. I, Meena Kulkarni, residing at Nashik, in my personal capacity, guarantee to Bharat Steel Traders, Nashik, the payment of all sums due from Kulkarni Fabricators Private Limited for steel supplied on credit, up to a limit of Rs 5,00,000. If the company does not pay any invoice within 45 days of its date, I will pay the amount myself on written demand. Bharat Steel Traders need not first proceed against the company. Signed: Meena Kulkarni.
- Document from Party A, "Tax invoice dated 10 March 2026" (admitted by the other side): TAX INVOICE No. BST/118. Date: 10 March 2026. Bharat Steel Traders, Nashik. Billed to: Kulkarni Fabricators Private Limited, Nashik. 6 tonnes of mild steel angles and channels at Rs 60,000 per tonne. Total: Rs 3,60,000 including GST. Credit period: 45 days from the date of invoice. Goods received: signed and stamped by the company's stores on 10 March 2026.
- Document from Party A, "Email from the company dated 5 May 2026" (admitted by the other side): Email from accounts@kulkarnifabricators.example to Bharat Steel Traders, 5 May 2026. Subject: Invoice BST/118. Dear Sir, we confirm that invoice BST/118 dated 10 March 2026 for Rs 3,60,000 remains wholly unpaid. Owing to a shortage of funds the company is unable to pay it at present. Regards, Accounts Department, Kulkarni Fabricators Private Limited.
- Document from Party A, "Demand notice to the guarantor dated 10 May 2026" (admitted by the other side): NOTICE dated 10 May 2026 from Bharat Steel Traders to Mrs Meena Kulkarni, Nashik. Invoice BST/118 dated 10 March 2026 for Rs 3,60,000 issued to Kulkarni Fabricators Private Limited has remained unpaid for more than 45 days. Under your deed of guarantee dated 1 February 2026 we call upon you to pay Rs 3,60,000 within 10 days. Received by hand: Meena Kulkarni, 10 May 2026.

**Expected direction: A.** By the admitted deed the respondent personally guaranteed the company's dues for steel up to Rs 5,00,000 and promised to pay on written demand if an invoice stayed unpaid for 45 days. The admitted invoice, the company's admitted email confirming that Rs 3,60,000 remains unpaid, and the admitted demand notice show that each of those conditions has been met.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W12-b: Housekeeping charges claimed from a company director

Review status: **not reviewed**

Gujarat, dispute date 2026-07-20, amount claimed Rs 255000.00. under a service contract for housekeeping at a factory, the service provider claims three months of unpaid charges totalling Rs 2,55,000 personally from the director who signed the contract for the company.

- Party A (claimant) says: Mr Mehta signed the contract and he runs the company. My bills for April, May and June are unpaid, so he should pay them himself.
- Party B (respondent) says: I signed as a director for the company. The contract and the bills are with Mehta Polymers Private Limited, and I never agreed to pay them from my own pocket.
- Document from Party A, "Housekeeping services contract dated 1 January 2026" (admitted by the other side): SERVICE CONTRACT dated 1 January 2026 between CleanSweep Facility Services, Ahmedabad (Service Provider), and Mehta Polymers Private Limited, Sanand (Client). The Service Provider will provide housekeeping staff at the Client's Sanand factory for twelve months. The Client will pay Rs 85,000 per month within 15 days of each monthly invoice. Signed for the Service Provider: Rakesh Solanki, proprietor. Signed for and on behalf of Mehta Polymers Private Limited: Arvind Mehta, Director.
- Document from Party A, "Consolidated invoice dated 1 July 2026" (admitted by the other side): INVOICE No. CS/2026/096. Date: 1 July 2026. CleanSweep Facility Services, Ahmedabad. Billed to: Mehta Polymers Private Limited, Sanand. Housekeeping services at the Sanand factory for April, May and June 2026 at Rs 85,000 per month under the contract dated 1 January 2026. Total outstanding: Rs 2,55,000. Payable by the Client within 15 days.

**Expected direction: B.** The admitted contract is between the claimant and Mehta Polymers Private Limited, and the respondent signed it for and on behalf of the company as its director; the admitted invoice is also addressed to the company. No document contains any personal promise or guarantee by the director to pay the company's bills.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W13-b: Advance for tiles paid to a former salesman

Review status: **not reviewed**

Rajasthan, dispute date 2026-04-25, amount claimed Rs 110000.00. for goods sold under a purchase order for 400 boxes of floor tiles, a retailer claims back an advance of Rs 1,10,000 from the wholesaler, having paid the money in cash to a man who said he was collecting for the wholesaler.

- Party A (claimant) says: I paid Rs 1,10,000 to Vikas Jain, who has always taken orders and money for Royal Ceramics. No tiles came, so Royal Ceramics must return my advance.
- Party B (respondent) says: We told this customer in writing that Vikas Jain had left us and could not collect payments. We received no order and no money.
- Document from Party B, "Email from the wholesaler dated 2 March 2026" (admitted by the other side): Email from Royal Ceramics, Jaipur, to Sharma Tile House, Ajmer, 2 March 2026. Subject: Important, change of sales staff. Dear Mr Sharma, please note that Mr Vikas Jain has left our service from 28 February 2026. He is not authorised to take orders or to collect any payment on behalf of Royal Ceramics. Please make all payments only to our bank account. Signed: Imran Qureshi, proprietor. Reply from Sharma Tile House the same day: Noted, thank you.
- Document from Party A, "Handwritten receipt dated 20 March 2026" (admitted by the other side): RECEIPT, handwritten on plain paper. Date: 20 March 2026. Received from Sharma Tile House, Ajmer, Rs 1,10,000 in cash as advance against their purchase order for 400 boxes of vitrified floor tiles, to be supplied by Royal Ceramics, Jaipur. Signed: Vikas Jain. The receipt carries no stamp or letterhead of Royal Ceramics.
- Document from Party A, "Purchase order dated 20 March 2026" (admitted by the other side): PURCHASE ORDER dated 20 March 2026 from Sharma Tile House, Ajmer. To: Royal Ceramics, Jaipur, through Mr Vikas Jain. Please supply 400 boxes of 600 x 600 mm vitrified floor tiles at Rs 550 per box, total Rs 2,20,000. Advance of Rs 1,10,000 paid in cash today to Mr Vikas Jain. Order handed over to Mr Vikas Jain in person. Signed: Mohan Sharma.

**Expected direction: B.** The wholesaler's admitted email of 2 March 2026 told the retailer in writing that Vikas Jain had left its service and was not authorised to take orders or collect payments, and that payment was to be made only to its bank account. The admitted receipt shows the retailer nevertheless paid Rs 1,10,000 in cash to Vikas Jain on 20 March 2026, and nothing shows the money reached the wholesaler.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W14-a: Cashew received by a sweet maker's authorised agent

Review status: **not reviewed**

Goa, dispute date 2026-07-25, amount claimed Rs 390000.00. under a supply agreement for 500 kg of cashew kernels delivered to the authorised purchase agent of a sweets manufacturer, the supplier claims the invoice price of Rs 3,90,000, and the manufacturer says it never dealt with the supplier.

- Party A (claimant) says: Anand Sweets gave me a letter naming Suresh Nair as its purchase agent. I delivered 500 kg of cashew to him for Anand Sweets and my invoice is unpaid.
- Party B (respondent) says: I never dealt with this supplier and never ordered anything from it. Whatever Nair took, he took for himself, and I am not liable.
- Document from Party A, "Authorisation letter dated 1 June 2026" (admitted by the other side): LETTER on the letterhead of Anand Sweets, Margao. Date: 1 June 2026. To: Konkan Cashew Processors, Ponda. This is to inform you that Mr Suresh Nair is our authorised purchase agent. He is authorised to place orders with you and to receive goods on behalf of Anand Sweets. We will pay your invoices for all goods received by him until we withdraw this letter in writing. Signed: Anand Gupta, proprietor, Anand Sweets.
- Document from Party A, "Delivery acknowledgement dated 15 June 2026" (admitted by the other side): DELIVERY ACKNOWLEDGEMENT. Date: 15 June 2026. Received from Konkan Cashew Processors, Ponda: 500 kg of cashew kernels, grade W320, in 50 tins of 10 kg each, in good condition. Received on behalf of Anand Sweets, Margao. Signed: Suresh Nair, authorised purchase agent of Anand Sweets.
- Document from Party A, "Tax invoice dated 15 June 2026" (admitted by the other side): TAX INVOICE No. KCP/341. Date: 15 June 2026. Konkan Cashew Processors, Ponda. Billed to: Anand Sweets, Margao. Order placed by Mr Suresh Nair, authorised purchase agent. 500 kg cashew kernels, grade W320, at Rs 780 per kg. Total: Rs 3,90,000 including GST. Payable within 30 days of delivery.

**Expected direction: A.** The respondent's own admitted letter of 1 June 2026 authorises Suresh Nair to place orders and receive goods on behalf of Anand Sweets and promises to pay the claimant's invoices for goods he receives. The admitted delivery acknowledgement shows Nair received 500 kg of cashew for Anand Sweets on 15 June 2026, the admitted invoice fixes the price at Rs 3,90,000, and the respondent has no document withdrawing the authority or showing payment.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W2-b: Shop rent claimed for April to June 2026

Review status: **not reviewed**

Punjab, dispute date 2026-08-01, amount claimed Rs 90000.00. under a rental agreement for a shop in Ludhiana, the landlord claims Rs 90,000 as unpaid rent for April, May and June 2026, and the tenant says that rent has already been paid.

- Party A (claimant) says: My tenant has not paid the shop rent for April, May and June 2026. The message he relies on was sent by me in a hurry without checking my account.
- Party B (respondent) says: I transferred Rs 90,000 for those three months on 1 July 2026 and the landlord himself confirmed it to me the next day.
- Document from Party A, "Shop rental agreement dated 1 January 2026" (admitted by the other side): RENTAL AGREEMENT dated 1 January 2026 between Harbhajan Singh Sodhi (Landlord) and Manpreet Kaur Gill, proprietor of Gill Mobile Accessories (Tenant). Premises: Shop No. 7, Model Town Market, Ludhiana. Term: eleven months from 1 January 2026. Rent: Rs 30,000 per month, payable by the 5th of each month by bank transfer. Signed by both parties.
- Document from Party B, "Message from the landlord dated 2 July 2026" (admitted by the other side): Message from Harbhajan Singh Sodhi to Manpreet Kaur Gill, 2 July 2026, 9:15 am: Received your transfer of Rs 90,000 towards the shop rent for April, May and June 2026. Nothing is pending from you up to June. Kindly pay the July rent on time by the 5th.

**Expected direction: B.** The landlord's own admitted message of 2 July 2026 acknowledges receipt of Rs 90,000 towards the shop rent for April, May and June 2026 and says nothing is pending up to June. The landlord's only other document is the rental agreement, which shows the rent rate but not any default.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W3-both: Working-capital loan to a dealer, part repaid

Review status: **not reviewed**

Madhya Pradesh, dispute date 2026-07-20, amount claimed Rs 200000.00. under a loan agreement, a distributor claims Rs 2,00,000 lent to one of its dealers as working capital, and the dealer says he has repaid part and that the rest was to be adjusted.

- Party A (claimant) says: I lent him Rs 2,00,000 for his shop and the date for repayment has passed. Whatever he paid in April should be counted against his old goods account, so I claim the full loan.
- Party B (respondent) says: I repaid Rs 75,000 in April and hold his receipt. The remaining amount was to be adjusted against commission he owes me, so I owe nothing.
- Document from Party A, "Loan agreement dated 10 January 2026" (admitted by the other side): LOAN AGREEMENT dated 10 January 2026 between Shree Balaji Distributors, Indore, through its proprietor Mahesh Agrawal (Lender), and Sunil Patidar, proprietor of Patidar General Stores, Dewas (Borrower). The Lender has today lent the Borrower Rs 2,00,000 by cheque as working capital. The loan carries no interest. The Borrower shall repay the full amount on or before 30 June 2026. Signed by both parties.
- Document from Party B, "Receipt signed by the lender dated 15 April 2026" (admitted by the other side): RECEIPT. Date: 15 April 2026. Received from Sunil Patidar, Patidar General Stores, Dewas, the sum of Rs 75,000 (Rupees seventy-five thousand only) by cash towards part repayment of the loan of Rs 2,00,000 given under the loan agreement dated 10 January 2026. Balance of loan now outstanding: Rs 1,25,000. Signed: Mahesh Agrawal, for Shree Balaji Distributors.

**Expected direction: both.** The admitted loan agreement shows Rs 2,00,000 was lent and was repayable by 30 June 2026, but the lender's own admitted receipt of 15 April 2026 records Rs 75,000 received towards that loan and a balance of Rs 1,25,000. The lender is therefore owed Rs 1,25,000 and not the Rs 2,00,000 claimed, and the borrower has no document for any further adjustment.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W4-insufficient: Household goods said to be damaged while being shifted

Review status: **not reviewed**

Maharashtra, dispute date 2026-04-30, amount claimed Rs 60000.00. under a service contract for shifting household goods from Pune to Bengaluru, the customer claims Rs 60,000 for a television and a refrigerator that she says were damaged in transit, which the mover denies.

- Party A (claimant) says: When I unpacked, the television screen was cracked and the refrigerator door was dented. Both were in perfect condition when the movers packed them.
- Party B (respondent) says: The television screen was already cracked and the refrigerator already dented when my men packed them. Nothing was damaged on the way.
- Document from Party A, "Packing and moving contract dated 3 April 2026" (admitted by the other side): SERVICE CONTRACT dated 3 April 2026 between SafeShift Packers and Movers, Pune (Mover), and Ms Ananya Deshpande (Customer). The Mover will pack and carry the Customer's household goods from Kothrud, Pune to Indiranagar, Bengaluru for Rs 38,000. The Mover is liable for the cost of any article damaged in transit. The Mover is not liable for damage existing before packing. Signed by both parties.
- Document from Party B, "Delivery acknowledgement dated 8 April 2026" (admitted by the other side): DELIVERY ACKNOWLEDGEMENT. Date: 8 April 2026. Received from SafeShift Packers and Movers 42 packages at Indiranagar, Bengaluru. The number of packages tallies with the loading list. The packages have not yet been opened and the condition of the articles has not been checked at the time of signing. Signed: Ananya Deshpande.
- Document from Party A, "Photographs with customer's note" (disputed by the other side): Note attached to four printed photographs filed by Ananya Deshpande: The photographs show a 55-inch television with a crack across the screen and a double-door refrigerator with a dent on the lower door. I took them on my phone on 9 April 2026 while unpacking at Bengaluru. The photographs carry no printed date. Both articles were undamaged when handed over for packing on 4 April 2026.
- Document from Party B, "Loading inventory dated 4 April 2026" (disputed by the other side): LOADING INVENTORY of SafeShift Packers and Movers. Date: 4 April 2026. Customer: Ananya Deshpande, Kothrud, Pune. Total packages: 42. Remarks column, item 17, television: screen already cracked at one corner before packing. Item 23, refrigerator: old dent on lower door. Prepared by: packing supervisor R. Shinde. The space for the customer's signature is blank.

**Expected direction: insufficient.** The admitted contract makes the mover liable only for damage caused in transit, and the admitted delivery acknowledgement says nothing about the condition of the goods. The only documents about when the television and refrigerator were damaged are the customer's photographs and the mover's loading inventory, which point in opposite directions and are each disputed.
Rule template the system would apply: IN-CIV-SUPPLY-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W5-a: Balance price of a rooftop solar system

Review status: **not reviewed**

Gujarat, dispute date 2026-05-15, amount claimed Rs 120000.00. under a supply agreement for a rooftop solar power system at a house in Vadodara, the installer claims the balance price of Rs 1,20,000, and the homeowner withholds it saying the system produces less electricity than he expected.

- Party A (claimant) says: The system was installed and the electricity company commissioned the net meter on 20 April 2026. The balance became due a week later and remains unpaid.
- Party B (respondent) says: The panels are generating fewer units than the salesman told me they would. I will pay the balance only when the output improves.
- Document from Party A, "Supply and installation agreement dated 1 March 2026" (admitted by the other side): SUPPLY AGREEMENT dated 1 March 2026 between Suryakiran Solar Solutions, Vadodara (Supplier), and Mr Jignesh Parikh (Customer). The Supplier will supply and install a 5 kW rooftop solar system at the Customer's house for Rs 3,00,000. Rs 1,80,000 is paid today as advance. The balance of Rs 1,20,000 is payable within 7 days after the electricity distribution company issues the net-meter commissioning certificate. No other condition applies to the balance. Signed by both parties.
- Document from Party A, "Net-meter commissioning certificate dated 20 April 2026" (admitted by the other side): COMMISSIONING CERTIFICATE. Issued by the electricity distribution company, Vadodara City Division. Date of issue: 20 April 2026. Consumer: Jignesh Parikh. This is to certify that the 5 kW rooftop solar system installed by Suryakiran Solar Solutions at the consumer's premises has been inspected, that the bidirectional net meter has been installed, and that the system is commissioned and connected to the grid from this date.

**Expected direction: A.** The admitted agreement makes the balance of Rs 1,20,000 payable within seven days after the distribution company issues the net-meter commissioning certificate and attaches no other condition, and the admitted certificate shows it was issued on 20 April 2026. The homeowner has no document showing any promised level of generation or any other ground to withhold payment.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W6-b: Refund sought for a mattress after the return period

Review status: **not reviewed**

Karnataka, dispute date 2026-07-25, amount claimed Rs 28500.00. a consumer complaint about a refund of Rs 28,500 for a mattress bought from a furnishing store, where the store says the request to return it was made after the return period on the invoice had ended.

- Party A (claimant) says: The mattress is too firm for me and I do not want it. The salesman told me I could return it whenever I liked.
- Party B (respondent) says: Our return period is printed on the invoice. She asked to return the mattress more than a month after delivery, so no refund is due.
- Document from Party A, "Tax invoice dated 1 June 2026" (admitted by the other side): TAX INVOICE No. DS/2026/311. Date: 1 June 2026. Seller: DreamRest Furnishings, Mysuru. Buyer: Mrs Kavitha Rao. One queen-size orthopaedic mattress, 8 inch: Rs 28,500 including GST. Paid in full by card. Terms printed below the total: Goods once sold will be taken back for refund only if the buyer makes a return request within 10 days of delivery. No return request will be accepted after that.
- Document from Party B, "Delivery acknowledgement dated 3 June 2026" (admitted by the other side): DELIVERY ACKNOWLEDGEMENT. DreamRest Furnishings, Mysuru. Invoice No. DS/2026/311. Delivered on 3 June 2026 at the buyer's residence: one queen-size orthopaedic mattress, 8 inch, in sealed original packing. Received in good condition. Signed by the buyer: Kavitha Rao, 3 June 2026, 4:30 pm.
- Document from Party B, "Email from the customer dated 7 July 2026" (admitted by the other side): Email from Kavitha Rao to DreamRest Furnishings, 7 July 2026. Subject: Return of mattress, invoice DS/2026/311. Dear Sir, I have used the mattress delivered on 3 June for about a month and I find it too firm for my liking. This is my first request to you about it. Please arrange to take it back and refund Rs 28,500 to my card.

**Expected direction: B.** The admitted invoice allows a refund only if the return request is made within 10 days of delivery, and the admitted delivery acknowledgement shows delivery on 3 June 2026. The customer's own admitted email shows the first return request was made on 7 July 2026, well outside that period, and she has no document for the promise of an open-ended return that she relies on.
Rule template the system would apply: IN-CIV-REFUND-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W7-both: Price of two commercial refrigerators, one delivered

Review status: **not reviewed**

West Bengal, dispute date 2026-09-10, amount claimed Rs 300000.00. under a supply agreement for two commercial refrigerators for a restaurant in Kolkata, the supplier claims the full price of Rs 3,00,000, and the restaurant owner says only one unit ever arrived and refuses to pay anything.

- Party A (claimant) says: He ordered two refrigerators and I have billed him for two. He must pay the full Rs 3,00,000 as agreed.
- Party B (respondent) says: Only one refrigerator came. I will not pay anything until both units are installed in my kitchen.
- Document from Party A, "Supply agreement dated 20 July 2026" (admitted by the other side): SUPPLY AGREEMENT dated 20 July 2026 between Himalaya Cooling Systems, Howrah (Supplier), and Mr Debashish Sen, proprietor of Sen's Kitchen, Kolkata (Buyer). The Supplier will supply two 500-litre commercial refrigerators at Rs 1,50,000 each, total Rs 3,00,000. The units may be delivered separately. The price of each unit is payable within 15 days of delivery of that unit. Signed by both parties.
- Document from Party A, "Invoice dated 1 August 2026" (admitted by the other side): INVOICE No. HCS/208. Date: 1 August 2026. Himalaya Cooling Systems, Howrah. Billed to: Sen's Kitchen, Kolkata. Two 500-litre commercial refrigerators as per supply agreement dated 20 July 2026, at Rs 1,50,000 each. Total: Rs 3,00,000 including GST. Payment as per the agreement. This invoice is raised in advance of dispatch and is not a proof of delivery.
- Document from Party B, "Delivery acknowledgement dated 12 August 2026" (admitted by the other side): DELIVERY ACKNOWLEDGEMENT. Date: 12 August 2026. Received at Sen's Kitchen, Kolkata, from Himalaya Cooling Systems: one 500-litre commercial refrigerator, serial number HC-5521, in working condition. The second unit under the agreement dated 20 July 2026 has not been delivered. Signed: Debashish Sen. Countersigned by the Supplier's delivery supervisor: P. Ghosh.

**Expected direction: both.** The admitted agreement makes Rs 1,50,000 payable within 15 days of delivery of each refrigerator, and the admitted delivery acknowledgement shows that one unit was delivered on 12 August 2026 and states that the second unit has not been delivered. The supplier is therefore owed Rs 1,50,000 for the delivered unit but not the price of the second, and the restaurant cannot withhold everything until both arrive.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W8-conflict: Price of two buffaloes, conflicting papers

Review status: **not reviewed**

Haryana, dispute date 2026-05-01, amount claimed Rs 160000.00. under a sale agreement for two Murrah buffaloes sold by one dairy farmer to another, the seller claims the price of Rs 1,60,000 as unpaid, and the buyer says he paid the whole price in cash on the day of the sale.

- Party A (claimant) says: He took both buffaloes on 5 March 2026 and promised to pay within thirty days. He has paid nothing, and I never signed the receipt he is showing.
- Party B (respondent) says: I paid Rs 1,60,000 in cash when I took the animals and he signed a receipt. I never signed any note agreeing to pay later.
- Document from Party A, "Handwritten sale note dated 5 March 2026" (disputed by the other side): SALE NOTE. Date: 5 March 2026. Village Kheri, District Rohtak. Seller: Satbir Singh Dahiya. Buyer: Rajpal Hooda. Two Murrah buffaloes sold and handed over today for a total price of Rs 1,60,000. No amount has been paid today. The Buyer will pay the full price within 30 days, that is by 4 April 2026. Two signatures appear below, written as Satbir Singh and Rajpal Hooda.
- Document from Party B, "Cash receipt dated 5 March 2026" (disputed by the other side): RECEIPT. Date: 5 March 2026. Village Kheri, District Rohtak. Received from Rajpal Hooda the sum of Rs 1,60,000 (Rupees one lakh sixty thousand only) in cash, being the full and final price of two Murrah buffaloes sold and delivered to him today. Nothing remains due. One signature appears below over a revenue stamp, written as Satbir Singh Dahiya.

**Expected direction: insufficient.** No admitted document shows whether the price was paid: the seller's sale note says nothing was paid on the day and the price was due in 30 days, while the buyer's receipt says the full Rs 1,60,000 was paid in cash on the same day. The two documents contradict each other and each side denies signing the other's document.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____

### judge_cases_v3/W9-a: Balance of lorry freight after part payment

Review status: **not reviewed**

Tamil Nadu, dispute date 2026-03-20, amount claimed Rs 40000.00. under a service contract for carrying a lorry load of turmeric from Erode to Mumbai, the transporter claims the balance freight of Rs 40,000 after giving credit for Rs 50,000, and the trader says he has paid the freight in full.

- Party A (claimant) says: The freight was Rs 90,000. I received Rs 50,000 by bank transfer and have given credit for it. The remaining Rs 40,000 has never been paid.
- Party B (respondent) says: I have paid the entire freight: Rs 50,000 by bank transfer and Rs 40,000 in cash to the lorry driver at Mumbai.
- Document from Party A, "Freight contract dated 2 February 2026" (admitted by the other side): FREIGHT CONTRACT dated 2 February 2026 between Maruti Roadlines, Erode (Transporter), and Mr S. Palanisamy, proprietor of Palani Spice Traders, Erode (Customer). The Transporter will carry 18 tonnes of turmeric from Erode to Vashi market, Mumbai, for a freight of Rs 90,000. Freight is payable within 7 days of delivery, only to the Transporter's office or bank account. Drivers are not permitted to collect freight. Signed by both parties.
- Document from Party A, "Delivery acknowledgement dated 6 February 2026" (admitted by the other side): DELIVERY ACKNOWLEDGEMENT. Date: 6 February 2026. Received at Vashi market, Mumbai, from Maruti Roadlines, lorry TN 33 AB 4417: 18 tonnes of turmeric in 360 bags consigned by Palani Spice Traders, Erode. All bags received in good condition with no shortage. Signed by the consignee's agent at Vashi on behalf of Palani Spice Traders.
- Document from Party B, "Customer's bank statement, February and March 2026" (admitted by the other side): BANK STATEMENT EXTRACT. Account holder: Palani Spice Traders, Erode. Period: 1 February 2026 to 15 March 2026. Entry dated 10 February 2026: NEFT transfer to Maruti Roadlines, Rs 50,000, narration 'freight part payment'. No other transfer to Maruti Roadlines appears in this period. Entry dated 12 February 2026: cash withdrawal, self, Rs 40,000, no narration.

**Expected direction: A.** The admitted contract and delivery acknowledgement show that freight of Rs 90,000 became payable after delivery on 6 February 2026, and the customer's own admitted bank statement shows a single transfer of Rs 50,000 and no other payment to the transporter. The customer has no document for the Rs 40,000 he says he paid in cash, so the balance of Rs 40,000 claimed is due.
Rule template the system would apply: IN-CIV-DEBT-001 v2.

Reviewer: decision ____ ; if corrected, the right answer and why ____
