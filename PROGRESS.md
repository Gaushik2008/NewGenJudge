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

## Phases 3, 5–12

Phase 3 (judgments) in progress. Others not started.
