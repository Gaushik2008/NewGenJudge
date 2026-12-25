# NewGenJudge

**Two Perspectives. One Evidence-Driven Resolution.**

NewGenJudge assesses Indian **civil** disputes by having two independent AI advocates argue
opposing sides, challenge each other's evidence and authorities, and submit to an independent
neutral assessment.

> NewGenJudge is not a court and does not give legal advice. Every output is an AI-assisted,
> **non-binding** assessment that needs review by a qualified Indian legal professional before
> anyone relies on it. Criminal matters are out of scope and are rejected.

## What works today

- Statute corpus from India Code (20 Acts, 1,817 sections) and 20 Supreme Court reports, all checksummed.
- Accounts, two-party cases, consent, invitations, confidential submissions, evidence with integrity checks.
- A civil-only scope guard that refuses criminal matters.
- Two advocates, a structured debate, cross-examination answered only by the real parties, a neutral judge that can abstain, ReverseTrial, stress test, label-swap bias test, fresh review, what-if, reconsideration, settlement.
- Every citation an agent makes is checked against the case record and the corpus; invented ones are refused.
- Reports in JSON, Markdown, HTML and PDF with an integrity hash.
- Historical replay of one reported judgment with the law frozen in time.

## What it is not

A small corpus, no Constitution or State law, no overruling data, no lawyer's review, no comparative evaluation. Read [docs/LEGAL_LIMITATIONS.md](docs/LEGAL_LIMITATIONS.md) and [docs/HACKATHON_READINESS.md](docs/HACKATHON_READINESS.md). [PROGRESS.md](PROGRESS.md) lists what is implemented and verified; nothing is claimed here that it does not back.

## Run locally

Requires [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 itself).

```bash
uv sync
cp .env.example .env
uv run alembic upgrade head
uv run python scripts/load_legal_data.py
PYTHONPATH=packages:apps/api:apps/worker uv run uvicorn ngj_api.main:app --reload
cd apps/web && pnpm install && pnpm dev      # http://localhost:5173
uv run pytest -q                             # from the repository root
uv run python scripts/demo.py 01-freelance-payment
```

The default database is SQLite under `var/` and the default model provider is a deterministic mock (labelled MOCK in every output). See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for PostgreSQL, Docker and real models, and [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for a walkthrough.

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
