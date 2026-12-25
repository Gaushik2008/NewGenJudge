# Progress

Only verified status goes here. "Verified" means a test or check in this repository ran and passed.

## Environment limits (affect what can be verified locally)

- Docker is not available to the development user, so PostgreSQL is verified in CI only
  (the `postgres` matrix job), not locally. Local development and tests use SQLite.
- No hosted AI provider credentials are configured. Local Ollama and a labelled mock provider
  are the only models available.

## Phase 1 — Repository foundation

| Item | Status |
|---|---|
| Project layout, Python 3.12 via uv | Implemented |
| Settings from environment (`NGJ_*`) | Implemented |
| Database base, Alembic wiring | Implemented, verified on SQLite |
| `/health`, `/ready` | Implemented, verified by tests |
| CI: lint + tests on SQLite and PostgreSQL | Implemented, awaiting first run |

## Phase 2 — Indian legal intelligence

| Item | Status |
|---|---|
| Statute ingestion from India Code (official API) | Implemented; 20 Acts, 1,817 provisions ingested |
| Checksummed packs + lock file; tampered pack refused | Implemented, verified by tests |
| Commencement handling (never guessed) | Implemented, verified by tests |
| Applicability on a date; evidence-law selection with review flag | Implemented, verified by tests |
| Statute citation parser and verifier (fabricated Act / section / wrong year caught) | Implemented, verified by tests |
| Case-citation extraction (SCC, AIR, SCR, INSC, SCC OnLine) | Implemented; verification against judgments waits for Phase 3 |
| BM25 statute search with Act filter | Implemented, verified by tests |
| Legal library API (`/legal/*`) | Implemented, verified by tests |
| Constitution of India | **Not ingested** (no record on India Code; manual import pending) |
| Indian Evidence Act, 1872; Tamil Nadu tenancy Act | **Not ingested** (see docs/LEGAL_DATA_SOURCES.md) |
| Per-section amendment history, Schedules/Orders/Rules | **Not available** from the source used |
| Embeddings / vector search / reranking | Not implemented |

## Phase 4 — Secure case management

| Item | Status |
|---|---|
| Accounts: argon2 passwords, opaque revocable session tokens (hashed at rest), rate-limited login | Implemented, verified by tests |
| Case membership with roles (parties, representatives, lawyers, mediator, reviewer) | Implemented, verified by tests |
| Server-side authorization on every case resource; outsiders get 404 | Implemented, verified by tests |
| Invitations bound to the invited email, single use, expiring | Implemented, verified by tests |
| Consent (processing, external AI) required before submissions | Implemented, verified by tests |
| Confidential submissions visible to own side only | Implemented, verified by tests |
| Access revocation, account deletion, two-party case deletion | Implemented, verified by tests |
| CivilScopeGuard (fixed rules): criminal rejected, mixed held for review, unclear not accepted | Implemented, verified by tests |
| Tamper-evident audit chain | Implemented, verified by tests |
| Model-assisted scope classification on top of the rules | Not implemented |
| Email delivery of invitations | Not implemented (token is returned to the inviter) |

## Phase 5 — EvidenceGraph (and calculation engine from Phase 8)

| Item | Status |
|---|---|
| Upload with real file-type sniffing (PDF, PNG, JPEG, text), 15 MB limit, content-addressed storage | Implemented, verified by tests |
| SHA-256 integrity; tampered stored file detected on download | Implemented, verified by tests |
| Path traversal neutralised; executables/archives rejected whatever their name | Implemented, verified by tests |
| ClamAV scanning when installed | Implemented; checked by hand once (not in the automated suite) |
| Text extraction: PDF text layer, plain text, OCR for images via Tesseract | Implemented; PDF/text verified by tests, OCR checked by hand once |
| Date and rupee-amount extraction; sourced chronology | Implemented, verified by tests |
| Disclosure control: undisclosed evidence invisible to the other side everywhere | Implemented, verified by tests |
| Duplicates, versions, opposing-side admit/dispute stance | Implemented, verified by tests |
| Chain of custody through audit events | Implemented, verified by tests |
| Typed graph (closed node/relation sets, no cross-case edges) | Implemented, verified by tests |
| Decimal money calculations with formula, inputs, assumptions | Implemented, verified by tests |
| Automated contradiction detection between documents | Not implemented yet (planned with the Investigator agent) |
| Expiring document URLs | Not implemented (downloads require a live session instead) |
| Encryption at rest | Not implemented (relies on disk/database encryption of the host) |

## Phases 3, 6–12

Phase 3 (judgments) in progress. Others not started.
