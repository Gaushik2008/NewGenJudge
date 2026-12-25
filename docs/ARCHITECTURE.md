# Architecture

```
apps/web  (React, Vite)  ──/api──▶  apps/api (FastAPI)  ──▶  PostgreSQL (SQLite in development)
                                         │  background task / apps/worker
                                         ▼
                              packages/ngj/orchestration.runner
        ┌────────────┬──────────────┬───────────────┬──────────────┬─────────────┐
   legal_engine  precedent_engine  evidence_engine  debate_engine  jurisdiction  calculation
   (statutes,    (judgments,       (files, graph,   (schemas,      (forum and    (Decimal
    citations)    authority)        chronology)      validation)    limitation)   arithmetic)
                                         ▲
                              agents (provider adapters, prompts, views)
```

## Decisions and why

| Decision | Reason |
|---|---|
| One Python distribution (`packages/ngj`) with sub-packages, not ten installable packages | Same boundaries, no packaging overhead. Each sub-package imports only what it needs. |
| A database-checkpointed stage runner instead of LangGraph | The pipeline is a fixed sequence with one loop and two pause points. A row with `stage` + JSON checkpoint gives durable execution, pause/resume, cancellation and crash recovery in about 100 lines and one fewer dependency. |
| Deterministic code wherever a rule exists | Scope guard, jurisdiction pointers, authority ranking, arithmetic, reference checking and the bias procedural checks are plain code with tests. Models are used only to read, argue and assess. |
| BM25 in process memory, no vector store yet | The corpus is about 1,800 provisions and 700 judgment pages. See the `shortcut:` note in `legal_engine/search.py` for when to move to PostgreSQL full-text and pgvector. |
| No transaction held across a model call | A model call can take minutes. Each stage commits before calling out; an unfinished stage is purged on retry (`purge_partial`). |
| Opaque bearer session tokens, hashed at rest | Revocable server-side; no cookie, so no CSRF surface. |
| Agents see disclosed material only | Whatever an advocate reads can surface in an argument the other side reads, so confidential submissions, undisclosed evidence and settlement ranges are never placed in any prompt. |

## Request path of a proceeding

1. `POST /cases/{id}/proceedings` creates a `Proceeding` row (`queued`) and schedules `advance`.
2. `advance` runs stages in order: intake → jurisdiction → facts → issues → research → openings → cross_exam → debate (repeats per round) → reverse → closings → judge → stress → bias → review → report.
3. After each stage the checkpoint is committed and an event row is written (read by `/events` and the SSE `/stream`).
4. A stage may pause (`waiting_human`, `waiting_consent`), halt (scope, consent to an external provider), fail (provider error) or exhaust its token budget. In every case the row says where it stopped and `POST /resume` continues from there.

## Known shortcuts (search the code for `shortcut:`)

- In-memory BM25 index per process.
- Per-process rate limiter.
- Audit hash chain appended without a cross-process lock.
- Proceedings run in an API background task; `apps/worker` recovers anything left queued or stalled.
