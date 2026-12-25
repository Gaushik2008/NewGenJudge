# Legal corpus audit

Written by `scripts/corpus_audit.py` on 2026-12-25. Counts are of the files in this repository.

| Item | Count |
|---|---:|
| Constitutional provisions (Articles extracted from the official PDF and read against it) | 13 (13, 14, 19, 21, 32, 39A, 136, 137, 141, 142, 226, 227, 300A) |
| Acts | 20 |
| Statutory provisions (sections) | 1817 |
| Provisions with empty text at source (repealed or omitted) | 13 |
| Judgments | 20 |
| Supreme Court judgments | 20 |
| High Court judgments | 0 |
| Consumer commission decisions | 0 |
| Tribunal and civil court decisions | 0 |
| Judgment pages with SCR page pinpoints (page-level citations) | 727 |
| Paragraph-level citations | 0 (reports are stored by page, not paragraph) |
| Citation-graph mentions (distinct SCR citations found in the reports) | 226 |
| Judgments with subsequent treatment reviewed by a lawyer | 0 of 20 |
| Unverified legal records | 0 |
| Historical replay packets | 2 (maula-bux-1969, murlidhar-chiranjilal-1961) |

## Integrity

All 20 statute packs, 1817 provision checksums and 20 judgment packs match their lock files.

## Sources

- Statute provisions by source host: {'indiacode.gov.in': 1817} (India Code, Government of India).
- Judgments by court: {'Supreme Court of India': 20}.
- Judgment verification status: {'official_text_via_mirror': 20}. `official_text_via_mirror` means the Supreme Court's own e-SCR PDF and metadata, obtained through the AWS Open Data mirror; the PDFs were not re-fetched from sci.gov.in, whose search is CAPTCHA-protected.
- Bench strength read from the report: {2: 9, 3: 4, 5: 2, 'unknown': 5}.

## Acts

| Key | Title | Sections | Commencement as published | Retrieved |
|---|---|---:|---|---|
| arbitration-act-1996 | The Arbitration and Conciliation Act, 1996 | 106 | 22-08-1996 | 2026-12-25 |
| bsa-2023 | The Bharatiya Sakshya Adhiniyam, 2023 | 170 | 1-7-2024 | 2026-12-25 |
| commercial-courts-act-2015 | The Commercial Courts Act, 2015 | 26 | 23-10-2015 | 2026-12-25 |
| consumer-protection-act-2019 | The Consumer Protection Act, 2019 | 107 | 24th July, 2020.-- S. 2 clauses (4), (13), (14), (16), (40), | 2026-12-25 |
| contract-act-1872 | The Indian Contract Act, 1872 | 268 | 1872-09-01 | 2026-12-25 |
| cpc-1908 | The Code of Civil Procedure, 1908 | 171 | 1909-01-01 | 2026-12-25 |
| dpdp-act-2023 | The Digital Personal Data Protection Act, 2023. | 44 | not published | 2026-12-25 |
| interest-act-1978 | The Interest Act, 1978 | 6 | 19-08-1981 | 2026-12-25 |
| it-act-2000 | The Information Technology Act, 2000 | 125 | 17-10-2000 | 2026-12-25 |
| legal-services-authorities-act-1987 | The Legal Services Authorities Act, 1987 | 40 | 09-11-1995 | 2026-12-25 |
| limitation-act-1963 | The Limitation Act, 1963 | 32 | 01-01-1964 | 2026-12-25 |
| mediation-act-2023 | The Mediation Act, 2023 | 65 | 9-10-2023 | 2026-12-25 |
| msmed-act-2006 | The Micro, Small and Medium Enterprises Development Act, 2006 | 35 | 02-10-2006 | 2026-12-25 |
| partnership-act-1932 | The Indian Partnership Act, 1932 | 74 | 1932-10-01 (except section 69) 1933-10-01 | 2026-12-25 |
| registration-act-1908 | The Registration Act, 1908 | 96 | 1909-01-01 | 2026-12-25 |
| rera-2016 | The Real Estate (Regulation and Development) Act, 2016. | 92 | 01-05-2016 | 2026-12-25 |
| sale-of-goods-act-1930 | The Sale of Goods Act, 1930 | 67 | 1930-07-01 | 2026-12-25 |
| specific-relief-act-1963 | The Specific Relief Act, 1963 | 48 | 01-03-1964 | 2026-12-25 |
| stamp-act-1899 | The Indian Stamp Act, 1899 | 97 | 1899-07-01 | 2026-12-25 |
| transfer-of-property-act-1882 | The Transfer of Property Act, 1882 | 148 | 1882-07-01 | 2026-12-25 |

## Judgments

| Key | Citation | Neutral citation | Decided | Bench | Pages |
|---|---|---|---|---:|---:|
| satyadhyan-ghosal-1960 | [1960] 3 S.C.R. 590 | 1960 INSC 84 | 1960-04-20 | unknown | 14 |
| murlidhar-chiranjilal-1961 | [1962] 1 S.C.R. 653 | 1961 INSC 125 | 1961-03-29 | unknown | 9 |
| fateh-chand-1963 | [1964] 1 S.C.R. 515 | 1963 INSC 1 | 1963-01-15 | unknown | 20 |
| maula-bux-1969 | [1970] 1 S.C.R. 928 | 1969 INSC 189 | 1969-08-19 | unknown | 8 |
| lucknow-development-authority-1993 | [1993] SUPP. 3 S.C.R. 615 | 1993 INSC 365 | 1993-11-05 | 2 | 23 |
| indian-medical-association-1995 | [1995] SUPP. 5 S.C.R. 110 | 1995 INSC 720 | 1995-11-13 | 3 | 42 |
| dawoodi-bohra-2004 | [2004] SUPP. 6 S.C.R. 1054 | 2004 INSC 720 | 2004-12-17 | 5 | 11 |
| anathula-sudhakar-2008 | [2008] 5 S.C.R. 331 | 2008 INSC 395 | 2008-03-25 | 2 | 26 |
| suraj-lamp-2009 | [2009] 9 S.C.R. 1048 | 2009 INSC 818 | 2009-05-15 | 2 | 10 |
| suraj-lamp-2011 | [2011] 11 S.C.R. 848 | 2011 INSC 739 | 2011-10-11 | 3 | 22 |
| kailash-nath-2015 | [2015] 1 S.C.R. 627 | 2015 INSC 22 | 2015-01-09 | 2 | 40 |
| energy-watchdog-2017 | [2017] 3 S.C.R. 153 | 2017 INSC 338 | 2017-04-11 | unknown | 61 |
| emaar-mgf-2018 | [2018] 14 S.C.R. 791 | 2018 INSC 1184 | 2018-12-10 | 2 | 37 |
| vidya-drolia-2019 | [2019] 3 S.C.R. 465 | 2019 INSC 290 | 2019-02-28 | 2 | 20 |
| pioneer-urban-2019 | [2019] 5 S.C.R. 1169 | 2019 INSC 458 | 2019-04-02 | 2 | 16 |
| arjun-panditrao-2020 | [2020] 7 S.C.R. 180 | 2020 INSC 453 | 2020-07-14 | 3 | 103 |
| imperia-structures-2020 | [2020] 12 S.C.R. 373 | 2020 INSC 625 | 2020-11-02 | 2 | 38 |
| vidya-drolia-2020 | [2020] 11 S.C.R. 1001 | 2020 INSC 697 | 2020-12-14 | 3 | 180 |
| dawoodi-bohra-2023 | [2023] 1 S.C.R. 293 | 2023 INSC 115 | 2023-02-10 | 5 | 24 |
| rutu-mihir-panchal-2025 | [2025] 4 S.C.R. 1983 | 2025 INSC 593 | 2025-04-29 | 2 | 23 |

## Live re-check against India Code

60 randomly chosen sections (fixed seed) were fetched again from India Code and compared by SHA-256: **60 identical**, 0 changed at source, 0 could not be fetched.

## What is absent

- The Constitution of India (so Article 141 and the other Articles are not quotable from the corpus; the precedent hierarchy rule is implemented in code and attributed to Article 141 without quoting it).
- Indian Evidence Act 1872, State laws, Schedules, Orders and Rules, rules under any Act.
- Per-section amendment history (historical versions of amended sections).
- Any court below the Supreme Court; any decision after the latest seed judgment that treats these cases.
