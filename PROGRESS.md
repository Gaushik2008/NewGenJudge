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

## Phases 3–12

Not started.
