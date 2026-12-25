# NewGenJudge

**Two Perspectives. One Evidence-Driven Resolution.**

NewGenJudge assesses Indian **civil** disputes by having two independent AI advocates argue
opposing sides, challenge each other's evidence and authorities, and submit to an independent
neutral assessment.

> NewGenJudge is not a court and does not give legal advice. Every output is an AI-assisted,
> **non-binding** assessment that needs review by a qualified Indian legal professional before
> anyone relies on it. Criminal matters are out of scope and are rejected.

## Status

Under active development. [PROGRESS.md](PROGRESS.md) lists what is implemented and verified,
and what is not. Nothing is claimed here that PROGRESS.md does not back.

## Run locally

Requires [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 itself).

```bash
uv sync
cp .env.example .env
uv run alembic upgrade head
PYTHONPATH=packages:apps/api:apps/worker uv run uvicorn ngj_api.main:app --reload
uv run pytest -q
```

The default database is SQLite under `var/`. Set `NGJ_DATABASE_URL` for PostgreSQL.

## Layout

| Path | Holds |
|---|---|
| `apps/api` | FastAPI service |
| `apps/worker` | Background worker |
| `apps/web` | React front end |
| `packages/ngj` | Engines: legal, precedent, evidence, debate, jurisdiction, calculation, agents, orchestration, security |
| `legal_data` | Public legal source manifests (no private case material) |
| `infrastructure/migrations` | Alembic migrations |
| `tests`, `benchmarks` | Tests and evaluation sets |

## Licence

MIT. See [LICENSE](LICENSE).
