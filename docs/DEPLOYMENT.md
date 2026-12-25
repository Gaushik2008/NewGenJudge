# Deployment

Nothing in this repository has been deployed publicly. Docker is not available on the development machine, so the container stack is verified in CI instead: on every push the `docker` job builds both images, starts PostgreSQL, the API, the worker and the web server with Compose, runs a complete workflow through nginx (`infrastructure/docker/smoke.sh`), checks the worker is running, restarts the stack and checks that the case, the report and the evidence file survived (`restart_check.sh`).

## Local development (verified)

```bash
uv sync
cp .env.example .env
uv run alembic upgrade head
uv run python scripts/load_legal_data.py            # statutes and judgments into the database
PYTHONPATH=packages:apps/api:apps/worker uv run uvicorn ngj_api.main:app --reload --port 8000
cd apps/web && pnpm install && pnpm dev             # http://localhost:5173, proxies /api to :8000
uv run pytest -q
```

Optional second process that recovers queued or stalled proceedings:
`PYTHONPATH=packages:apps/api:apps/worker uv run python -m ngj_worker.main`

## A real model

```bash
NGJ_LLM_PROVIDER=ollama NGJ_LLM_MODEL=<a model from `ollama list`>      # local, no consent to external AI needed
NGJ_LLM_PROVIDER=openai_compatible NGJ_LLM_BASE_URL=https://.../v1 NGJ_LLM_MODEL=... NGJ_LLM_API_KEY=...
```

**Context window.** Prompts for the judge and later debate rounds run to several thousand tokens. Ollama's default context is 4,096 tokens and it truncates silently, so create a variant with a larger window and use that:

```bash
printf 'FROM qwen3.5:4b\nPARAMETER num_ctx 16384\n' > Modelfile && ollama create ngj-qwen3.5-4b-16k -f Modelfile
```

The model must be one the endpoint lists at `/v1/models`; otherwise the proceeding fails with the list of available models. With a non-local endpoint every party must tick "external AI" consent or the proceeding halts. Hosted providers may charge; none has been used.

## Docker Compose (verified in CI on GitHub's runners; not run locally)

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env
docker compose up --build        # web on http://localhost:8080 (bound to localhost only)
```

Services: `db` (PostgreSQL 16 with pgvector), `api` (migrates, loads the legal corpus, serves), `worker`, `web` (nginx, unprivileged, serves the built front end and proxies `/api`). Volumes: `db`, `storage` (evidence files).

## PostgreSQL

Set `NGJ_DATABASE_URL=postgresql+psycopg://user:password@host:5432/newgenjudge`. The full test suite runs against PostgreSQL 16 in CI on every push.

## Health

`GET /health` (process up) and `GET /ready` (database reachable; reports the configured provider).

## Before any real use

TLS termination in front of nginx; database and volume backups (none are configured); encryption at rest on the host; a shared rate limiter and audit-chain lock if more than one API process runs (see `shortcut:` notes); ClamAV signature updates; and legal review (docs/LEGAL_LIMITATIONS.md).
