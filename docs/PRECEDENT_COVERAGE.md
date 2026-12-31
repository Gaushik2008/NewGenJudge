# Precedent coverage matrix

Written by `scripts/gen_rule_authorities.py`; do not edit by hand. Everything here is provisional and unreviewed.

## Why so few sections are covered

The corpus holds 619 judgments: 499 of the Supreme Court and 120 of the Madras High Court; no consumer commission decision. Three causes were separated:

1. **Missing authorities (the main cause).** 55 judgments mention the Contract Act at all, 8 the Sale of Goods Act, 10 a surety or guarantor, 2 the Consumer Protection Act 2019 (against 57 for the 1986 Act it replaced). The corpus was selected by broad civil topics, not by the provisions the rule templates cite. The judgments under the 1986 Act may bear on the consumer template, but which of its sections correspond to the 2019 Act's is a question for a lawyer and is not mapped.
2. **Citation extraction (a real but small cause).** The first matcher required "section N" next to the Act's name and missed lists such as "ss. 73 and 74" and mentions outside numbered paragraphs. The matcher now reads lists and searches every page; the counts below are with it.
3. **Indexing.** No fault found: every judgment has its pages; 487 have numbered paragraphs and 497 a reporter's headnote. Older reports have no paragraph numbers, so their provenance is by page.

A targeted crawl of the official e-SCR reports (300 reports of 2017 examined with a filter for guarantee, surety, agency and sale of goods) found none centred on those provisions. Filling the gap needs named leading authorities chosen by a lawyer; `scripts/expand_sc_corpus.py --require` and `scripts/import_judgment.py` can then ingest them from official sources. No authority has been added from memory, and none is invented.

## Matrix

### IN-CIV-PARTY-001 v4: Who is bound: own capacity, representative capacity, agency and guarantee

| | |
|---|---|
| Elements (burden) | P1 (claimant); P2 (claimant); P3 (claimant); P4 (claimant) |
| Defences and answers (burden) | N1 (respondent); N2 (respondent) |
| Exceptions not decided by the template | apparent authority on disputed conduct (section 237); liability of a pretended agent to the person misled (section 235); lifting the corporate veil; whether silence on who contracted amounts to admission under the rules of pleading (Order VIII Rule 5 CPC); actual authority continuing despite a notice of termination; ratification of an unauthorised act (sections 196 to 200) |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:126 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:128 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:182 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:186 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:188 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:226 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:230 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:233 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:235 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:237 | 0 | 0 | 0 | none | none | no authority held |

### IN-CIV-DEBT-001 v2: Recovery of a sum due under an agreement (invoice, fee, price, loan)

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | whether interest should be awarded; limitation (the three-year periods of the Limitation Act, 1963 are not computed) |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:37 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |

### IN-CIV-REFUND-001 v2: Return of money paid (refund, deposit, advance, booking amount)

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | whether a forfeiture clause is a penalty (section 74: reasonable compensation is for a court); consumer-law unfair-term arguments |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:37 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |

### IN-CIV-SUPPLY-001 v2: Failure to deliver or perform, or defective goods or services

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant); E3 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent); D3 (respondent) |
| Exceptions not decided by the template | quantum of unliquidated damages; fitness for purpose and merchantable quality (Sale of Goods Act, section 16) |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |
| sale-of-goods-act-1930:57 | 0 | 0 | 0 | none | none | no authority held |
| sale-of-goods-act-1930:59 | 0 | 0 | 0 | none | none | no authority held |

### IN-CIV-DELAY-001 v2: Agreed damages for delay or breach

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant); E3 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | whether the named sum is reasonable compensation or a penalty: section 74 leaves this to the court, so a finding for the claimant on this rule is always subject to legal review |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:74 | 6 | 1 | 0 | sc-2019-insc-286 p. 885, p. 886, p. 895; maula-bux-1969 p. 928, p. 930, p. 932; sc-2019-insc-1187 p. 795 | treatment unknown | ratio and obiter unclassified |
| contract-act-1872:55 | 4 | 0 | 0 | sc-2018-insc-33 para 8; sc-2018-insc-323 para 11; kailash-nath-2015 p. 646 | treated without adverse note; treatment unknown | no High Court authority |
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |

### IN-CIV-CONTRACT-000 v2: Claim under an agreement (general)

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant); E3 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | quantum of damages; specific performance (discretionary under the Specific Relief Act, 1963) |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| contract-act-1872:37 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |

### IN-CIV-CONSUMER-001 v1: Consumer complaint: defective goods, deficient service, or a refund the seller's terms allow

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | whether a term is an unfair contract term; compensation for harassment or mental agony; which relief under section 39 is appropriate |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| consumer-protection-act-2019:2 | 0 | 0 | 0 | none | none | no authority held; no consumer commission decision held |
| consumer-protection-act-2019:35 | 0 | 0 | 0 | none | none | no authority held; no consumer commission decision held |
| consumer-protection-act-2019:39 | 0 | 0 | 0 | none | none | no authority held; no consumer commission decision held |
| consumer-protection-act-2019:69 | 0 | 0 | 0 | none | none | no authority held; no consumer commission decision held |

### IN-CIV-DEPOSIT-TN-001 v1: Refund of a tenancy security deposit (Tamil Nadu)

| | |
|---|---|
| Elements (burden) | E1 (claimant); E2 (claimant) |
| Defences and answers (burden) | D1 (respondent); D2 (respondent) |
| Exceptions not decided by the template | what is normal wear and tear; whether the tenancy is registered as the Act requires and the effect if it is not |

| Provision | Supreme Court | High Court | Consumer commissions | Verified passages (paragraph or page) | Later treatment in the corpus | Gap |
|---|---:|---:|---:|---|---|---|
| tn-tenancy-act-2017:11 | 0 | 0 | 0 | none | none | no authority held |
| contract-act-1872:73 | 9 | 1 | 0 | kailash-nath-2015 p. 631, p. 659, p. 661; murlidhar-chiranjilal-1961 p. 653, p. 656, p. 661; sc-2019-insc-1395 para 17, para 19 | treated without adverse note; treatment unknown | ratio and obiter unclassified |

## What the structure of each candidate contains

For each candidate judgment `legal_data/rules/authorities-v1.json` holds, with paragraph or page: the reporter's headnote (kept apart, as the reporter's words), paragraphs that report a party's submission, paragraphs that state a finding, separate or dissenting opinions, candidate obiter (cue phrases such as "we need not decide"), the final disposition from the official metadata, hierarchy and later treatment. These are cue-phrase classifications: most paragraphs carry no cue and are left unclassified. Material facts and legal issues are available only as the reporter summarised them. Nothing here is treated by the system as binding law, and no candidate is applied by the rule evaluation.

---

## 5.0 addendum (31 December 2026)

No corpus was added in this round (the brief says not to grow the 619-judgment corpus indiscriminately). The new `legal_data/rules/authority-decision-table-v1.json` is grounded in the **statutory text** of Contract Act ss.126-128, 182, 186-188, 196-200, 201-210, 226, 228, 230, 233, 235 and 237 as held in the corpus; it is not case-law authority. The precedent gap identified above is unchanged and remains most acute for agency, representative capacity, corporate contractual liability, personal guarantees, termination/notice of authority, deposits/deductions and contractual damages. The earlier targeted crawl of 300 official reports found no agency/guarantee authority; closing this needs a purposeful, lawfully-sourced crawl and lawyer mapping of ratio/obiter, not a larger generic corpus. Candidate authorities for v6 rules are regenerated by `scripts/gen_rule_authorities.py` and stay provisional.
