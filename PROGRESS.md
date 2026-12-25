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

## Phases 2–12

Not started.
