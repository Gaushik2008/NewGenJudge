# Indian legal framework in the system

## Statutes in the verified corpus (India Code, retrieved 25 December 2026)

Code of Civil Procedure 1908 (sections only), Indian Contract Act 1872, Specific Relief Act 1963, Limitation Act 1963 (sections only), Bharatiya Sakshya Adhiniyam 2023, Consumer Protection Act 2019, Arbitration and Conciliation Act 1996, Mediation Act 2023, Legal Services Authorities Act 1987, Commercial Courts Act 2015, Interest Act 1978, Transfer of Property Act 1882, Registration Act 1908, Indian Stamp Act 1899, Sale of Goods Act 1930, Indian Partnership Act 1932, MSMED Act 2006, RERA 2016, Information Technology Act 2000, Digital Personal Data Protection Act 2023. 1,817 provisions in all.

## Constitution (13 Articles, from the official PDF on India Code)

Articles 13, 14, 19, 21, 32, 39A, 136, 137, 141, 142, 226, 227 and 300A are in the corpus as verified text and can be cited and opened in the Legal Library.

How they are used:

- **Article 141** is quoted from the corpus as the basis of the precedent rule (Supreme Court decisions bind; only the ratio binds).
- Constitutional Articles are **never retrieved automatically** for a private dispute. Fundamental rights are generally enforceable against the State, not against every private person, and Articles 32, 136, 142, 226 and 227 describe powers of constitutional courts that this system does not have. A test asserts they are excluded from retrieval.
- There is **no engine that reasons about** when a constitutional provision applies (public-law versus private-law remedies, horizontal application). That part of the brief is not built; a matter that turns on it should go to a lawyer.

## Not in the corpus

- The rest of the Constitution.
- Indian Evidence Act 1872; Tamil Nadu and other State tenancy, stamp and registration laws; Schedules (including the Limitation Act Schedule and the CPC Orders and Rules); rules made under any Act; High Court rules.

## How applicable law is chosen

- An Act's status on a date uses only the commencement date and repeal flag published by India Code. Staged commencements are reported as unverified, never guessed.
- Evidence law: on or after the Adhiniyam's commencement → BSA 2023; before → flagged for review with the savings clause attached, because the 1872 Act is not in the corpus.
- Per-section amendment history is not tracked. Statute text is the text as published on the retrieval date, so "amendment applicability" is answered honestly as unknown: the Legal Library says so on the timeline.
- Dates are handled by the TemporalLegalEngine (`packages/ngj/temporal_engine`): day-first reading, a document's own convention, ambiguity, limitation windows with leap-year handling, and eligibility of a precedent as of a date. 261 frozen scenarios cover it (`benchmarks/temporal/scenarios.jsonl`).

## Design principles taken from constitutional values

Equal procedural treatment of both sides (same turns, same limits, measured), reasons for every finding, the right to be heard (cross-examination questions go to the real party; silence proves nothing), and reconsideration by a fresh reviewer. The system claims no power of any court.
