# NewGenJudge

**Two Perspectives. One Evidence-Driven Resolution.**

NewGenJudge assesses Indian **civil** disputes by having two independent AI advocates argue
opposing sides, challenge each other's evidence and authorities, and submit to an independent
neutral assessment.

> NewGenJudge is not a court and does not give legal advice. Every output is an AI-assisted,
> **non-binding** assessment that needs review by a qualified Indian legal professional before
> anyone relies on it. Criminal matters are out of scope and are rejected.

## What works today

- Statute corpus from India Code (22 Acts including the Tamil Nadu tenancy Act and the Madras City Civil Court Act, plus the Constitution of India from legal_data/constitution/), 1,895 provisions (1,882 with text), 12,076 judgment pages, 620 judgments, all checksummed.
- Accounts, two-party cases, consent, invitations, confidential submissions, evidence with integrity checks.
- A civil-only scope guard that refuses criminal matters.
- Two advocates, a structured debate, cross-examination answered only by the real parties, a neutral judge that can abstain, ReverseTrial, stress test, label-swap bias test, fresh review, what-if, reconsideration, settlement.
- Every citation an agent makes is checked against the case record and the corpus; invented ones are refused. Cited evidence is also checked for whether it backs the claim (quotations, figures, relevance), and every date a model writes is checked against the documents.
- **Deterministic 5.0 foundation (no model call):** a Party Identity Resolver (trading names vs owners, admissions, representatives, guarantors, provenance), an Authority Verification Engine with a twelve-row Contract Act decision table (actual/implied/apparent authority, s.208 notice of termination, ratification, the rule that a representative's own receipt cannot prove authority), a stable-id Evidence Reference Resolver with logged unique-match recovery, and an exact-Decimal Remedy Ledger (deposits, set-off caps, multiple claims, whole/part extent reconciliation). A deterministic layer applies these to the symbolic condition table with an audited before/after record.
- Three execution modes (express, standard, comprehensive) with the same safeguards.
- One full proceeding run end to end on a real local model, with its trace committed ([docs/REAL_MODEL_RUN.md](docs/REAL_MODEL_RUN.md)).
- Reports in JSON, Markdown, HTML and PDF with an integrity hash.
- Historical replay of two reported judgments with the law frozen in time.

## Experimental (off by default, measured in docs/BENCHMARK_REPORT.md)

- **Symbolic mode**: provisional rule templates with burdens and defences (docs/LEGAL_RULES.md); who is bound is decided first; every condition is read twice independently and the result follows by rule, then the deterministic 5.0 layer checks identity, authority, references and money. On fourteen cases never run before, with the hosted model: 12 right, none for the wrong party, about 6,100 tokens and 29 seconds a case, against 4 of 12 for a single model with retrieval. The templates are unreviewed by any lawyer and the cases are simple and synthetic. A later run of one of those cases found for the wrong side (1 in 83 runs; rule library v5 narrowed that defect). **Library v6** adds the root-cause corrections (principal-source authority P3, capacity-admission P5, s.208 notice N2, a sale-of-goods rejection defence D3 and arithmetic descriptors) and is shipped as a selectable **candidate** (`NGJ_RULE_LIBRARY=6`); the measured **v5 stays the active default** until a frozen v6 validation and lawyer review. Offered in the start form with the provisional warning, with optional adaptive advocacy that is built but unmeasured. Coverage of precedents: docs/PRECEDENT_COVERAGE.md. Proposed further measurement: docs/INFERENCE_BUDGET.md.
- **Tests:** 638 pytest tests (unit, integration, security; SQLite locally, PostgreSQL in CI) and 40 Playwright browser tests, all passing on the 5.0 deterministic foundation; `ruff check .` and the production web build are clean.
- **Judge-first mode** and four assessment options: measured, not adopted.
- Why they exist and what failed before: docs/ROOT_CAUSE_AUDIT.md.

## What it is not

A small corpus, no State law, no High Court decisions, no overruling data, no lawyer's review, and no evaluation of reasoning quality. Read [docs/LEGAL_LIMITATIONS.md](docs/LEGAL_LIMITATIONS.md) and [docs/HACKATHON_READINESS.md](docs/HACKATHON_READINESS.md). [PROGRESS.md](PROGRESS.md) lists what is implemented and verified; nothing is claimed here that it does not back.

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
| `packages/ngj` | Engines: legal, precedent, evidence, evidence_refs, identity, authority, debate, jurisdiction, calculation (incl. the remedy ledger), symbolic (incl. the deterministic layer and issue compiler), agents, orchestration, security |
| `legal_data` | Public legal source manifests (no private case material) |
| `infrastructure/migrations` | Alembic migrations |
| `tests`, `benchmarks` | Tests and evaluation sets |

## Licence

MIT. See [LICENSE](LICENSE).
