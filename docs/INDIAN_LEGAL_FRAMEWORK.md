# Indian legal framework in the system

## Statutes in the corpus (India Code, retrieved 25 December 2026)

Code of Civil Procedure 1908 (sections only), Indian Contract Act 1872, Specific Relief Act 1963, Limitation Act 1963 (sections only), Bharatiya Sakshya Adhiniyam 2023, Consumer Protection Act 2019, Arbitration and Conciliation Act 1996, Mediation Act 2023, Legal Services Authorities Act 1987, Commercial Courts Act 2015, Interest Act 1978, Transfer of Property Act 1882, Registration Act 1908, Indian Stamp Act 1899, Sale of Goods Act 1930, Indian Partnership Act 1932, MSMED Act 2006, RERA 2016, Information Technology Act 2000, Digital Personal Data Protection Act 2023. 1,817 provisions in all. Added since: the Madras City Civil Court Act 1892 (18 sections) and the Tamil Nadu Regulation of Rights and Responsibilities of Landlords and Tenants Act 2017 (47 sections, from a PRS-prepared copy hosted on India Code; see LEGAL_DATA_SOURCES.md).

## Constitution (13 Articles, from the official PDF on India Code)

Articles 13, 14, 19, 21, 32, 39A, 136, 137, 141, 142, 226, 227 and 300A are in the corpus as verified text and can be cited and opened in the Legal Library.

How they are used:

- **Article 141** is quoted from the corpus as the basis of the precedent rule (Supreme Court decisions bind; only the ratio binds).
- Constitutional Articles are **never retrieved automatically** for a private dispute. Fundamental rights are generally enforceable against the State, not against every private person, and Articles 32, 136, 142, 226 and 227 describe powers of constitutional courts that this system does not have. A test asserts they are excluded from retrieval.
- A **constitutional applicability triage** (`constitutional/applicability.py`) classifies a described dispute as private, State-as-contracting-party or public-law from fixed keyword rules, and says for each of the 13 Articles whether it is relevant, indirectly relevant or not applicable, with the reason. It runs in every proceeding and has positive and negative tests. It is triage: whether a body is "the State", and whether a writ lies, are flagged for a lawyer, and no Article is ever applied to decide a private dispute.

## Not in the corpus

- The rest of the Constitution.
- Indian Evidence Act 1872; State laws other than the Tamil Nadu tenancy Act; State stamp and registration amendments; Schedules (including the Limitation Act Schedule and the CPC Orders and Rules); rules made under any Act; High Court rules.

## How applicable law is chosen

- An Act's status on a date uses only the commencement date and repeal flag published by India Code. Staged commencements are reported as unverified, never guessed.
- Evidence law: on or after the Adhiniyam's commencement → BSA 2023; before → flagged for review with the savings clause attached, because the 1872 Act is not in the corpus.
- Section-level amendment events are recorded with their effective dates where India Code gives them. A query for a section as of a dispute date and a proceeding date says whether the corpus text applied then, or that only later-amended text is held. The earlier wording itself is never available.
- Dates are handled by the TemporalLegalEngine (`packages/ngj/temporal_engine`): day-first reading, a document's own convention, ambiguity, limitation windows with leap-year handling, and eligibility of a precedent as of a date. 261 frozen scenarios cover it (`benchmarks/temporal/scenarios.jsonl`).

## Design principles taken from constitutional values

Equal procedural treatment of both sides (same turns, same limits, measured), reasons for every finding, the right to be heard (cross-examination questions go to the real party; silence proves nothing), and reconsideration by a fresh reviewer. The system claims no power of any court.
