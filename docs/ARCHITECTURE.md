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
| BM25 in process memory, no vector store yet | The corpus holds 1,895 provisions (1,882 with text) across 23 Acts and 12,076 judgment pages across 620 judgments. See the `shortcut:` note in `legal_engine/search.py` for when to move to PostgreSQL full-text and pgvector. |
| No transaction held across a model call | A model call can take minutes. Each stage commits before calling out; an unfinished stage is purged on retry (`purge_partial`). |
| Opaque bearer session tokens, hashed at rest | Revocable server-side; no cookie, so no CSRF surface. |
| Agents see disclosed material only | Whatever an advocate reads can surface in an argument the other side reads, so confidential submissions, undisclosed evidence and settlement ranges are never placed in any prompt. |

## Three layers of checking on anything a model writes

1. **Shape** (`debate_engine/schemas.py`): output must validate; two repair attempts, counted.
2. **Existence** (`debate_engine/validate.py`): evidence ids, provisions, judgments and pages must exist and be citable; prose citations must resolve.
3. **Support and time** (`debate_engine/support.py`, `temporal_engine/engine.py`): quoted words must be in the cited document; a quotation that stops before a qualifier is flagged; figures must be in the cited document; the claim must share distinctive words with what it cites; a cited report page must relate to the point; every date must be a date found in the record. Failures downgrade the point (evidence → allegation, law → inference), strike the date, and are logged in the report.

## How an argument is built (evidence first)

1. Issues are framed; each advocate retrieves law separately.
2. Each call shows the advocate, for every document, the opening lines plus the sentences closest to the issue (the full document is in the inspector), the verified dates, and an outline of the debate with full text only for the points it must answer.
3. The advocate returns points. A document it named only in the sentence ("the email (id=3)") is recovered as a citation if it exists and is citable.
4. Points that still cite nothing go back once ("repair") with the documents and law, to be given a real reference or marked unsupported. The system attaches nothing itself.
5. Every reference is validated (existence, paragraph, quotation), then checked for support, then given its five verification levels (`debate_engine/levels.py`).
6. Unsupported points are kept as allegations or inferences and are never treated as established.
7. The judge assesses each issue in its own call from a dossier of that issue; the recommendation is composed by rule from the findings.

Source coverage = supported material assertions / all material assertions, computed per proceeding (`orchestration/report.py`).

## Execution modes

| Mode | Model calls | Stages |
|---|---|---|
| express | 3 + one per issue (+ up to 2 repairs) | intake, jurisdiction, facts (by rule), issues, research, openings, judge, report |
| standard | 7 + one per issue (+ repairs) | express + one debate round + procedural fairness checks |
| comprehensive | about 20–30 | everything: model fact extraction, cross-examination, up to four rounds, ReverseTrial, closings, stress test, label-swap test, independent review |

The checks in the three layers above, masking, consent and the judge guards are identical in every mode (`ALWAYS_ON` in `orchestration/runner.py`; a test runs the fabrication attack in express mode). `GET /modes` lists what each mode omits and the same list is printed on the report. A fourth arm, `baseline` (one model with retrieval, no advocates), exists only for ablation.

Reading tasks (facts, issues, questions) can be routed to a smaller model with `NGJ_LLM_MODEL_FAST`; argument, judgment and review always use the main model.

## Symbolic layer (experimental)

`packages/ngj/symbolic/engine.py` and `legal_data/rules/`. A rule template fixes, before any model is asked, what the claimant must show and what the respondent may show in answer, with the burden on each. One model call reads the record against those conditions (five statuses: established, not established, disputed, unknown, inapplicable) and must give the words it relies on; code locates those words in the record, downgrades anything resting on a disputed document or on a party's own assertion, and applies the burdens. An Element Review Judge reads the same conditions independently, without seeing the first reading. Where the two differ on a condition, that condition alone is read a third time; if no two readings agree it stays unknown and, where the result turns on it, the issue goes to a person. The result follows from the settled conditions by rule, so a label cannot contradict its own table.

Who is bound is decided first (rule IN-CIV-PARTY-001): the claimant must show one of P1 to P4 (own name, personal undertaking or guarantee, authorised agent, or the respondent's own admission that the dealing was its own); the respondent may show N1 (an admitted document names someone else and he acted only for them) or N2 (the claimant had been told of the lack of authority). With no P established, an N established gives the respondent the better-supported position; neither gives no view. A passage a reader stitches from two documents is accepted only if every sentence is in the record, and the weakest source decides.

With the option `advocacy`, each advocate is shown the table and may challenge up to three statuses on words copied from the record. A challenge is argument, never evidence: one whose words are not in the record is an unsupported premise, one against the advocate's own client is discarded, and the rest only send the condition to a fresh reading that passes the same record check. Measured on fourteen untouched cases it changed two results, one for the better and one for the worse, at about 75% more tokens, so it is off by default.

With `advocacy: "adaptive"` the advocates are called only where `symbolic.engine.triggers` finds a reason in the table, and only on those conditions; a table with no trigger costs no advocate call. An established answer on who is bound defeats the condition it answers (library v5): authority read from a document does not stand beside proof that the claimant had been told there was none.

Each finding lists candidate authorities (`legal_data/rules/authorities-v1.json`): corpus judgments that name a section the template cites, found by section number. They are shown as candidates and never applied. `NGJ_RULE_LIBRARY` pins a library version so that a benchmark row can be repeated; `legal_data/rules/library.json` records the active (measured v5) and candidate (v6) pointers, and `load_rules(version=...)` selects one. Discretionary questions are listed on each rule as not formalised and are never decided. See docs/ROOT_CAUSE_AUDIT.md for why this layer exists and docs/LEGAL_RULES.md for the templates, all of which are provisional.

## Deterministic 5.0 foundation

Four model-free engines sit beside the symbolic table and are orchestrated by `packages/ngj/symbolic/deterministic.py` after the two readings and before the final rule evaluation. Every table change is an audited `Correction` (condition, field, before/after, reason, source); disputed or ambiguous material is left for a person.

- `ngj.identity.resolver` builds a provenance-bearing entity/relationship graph (natural persons, companies, partnerships, trading names, representatives, principals, guarantors), binds A/B to contract roles, and separates express/conduct/pleading admission from silence and unchallenged allegation. A trading name identifies the trading entity but never proves its owner by itself.
- `ngj.authority.engine` derives authority facts from the record and applies `legal_data/rules/authority-decision-table-v1.json` (twelve rows, Contract Act ss.126-237). The representative self-source rule and the s.208 third-party-notice rule drive the W13/C4 outcome; a principal's own letter drives actual authority (C5); ratification and fresh grant are the later cures.
- `ngj.evidence_refs.resolver` assigns stable content-addressed ids to documents/pages/paragraphs/sentences, validates a reference (existence, quotation, speaker, party, dates, amounts), and recovers a wrong document only on a unique verified match, writing a recovery log; ambiguity is never silently resolved.
- `ngj.calculation_engine.ledger` is exact-`Decimal` money arithmetic with three separated layers — legal permission, factual establishment, arithmetic — plus set-off caps, multiple claim lines, alternative scenarios and `check_extent`, which reconciles a model's whole/part label with the figures.

The issue compiler (`ngj.symbolic.issues`) ranks multiple causes of action with a per-term selection log, keeps the requested relief out of the factual conditions, and escalates weak matches. The runner stores the identity/authority/reference/remedy result under `finding.symbolic.deterministic` and the compiler summary under `finding.symbolic.issue_compiler`; the courtroom renders a read-only panel. None of these engines calls a model or decides the law.

## Request path of a proceeding

1. `POST /cases/{id}/proceedings` creates a `Proceeding` row (`queued`) and schedules `advance`.
2. `advance` runs the stages of the chosen mode in order (comprehensive: intake → jurisdiction → facts → issues → research → openings → cross_exam → debate (repeats per round) → reverse → closings → judge → stress → bias → review → report).
3. After each stage the checkpoint is committed and an event row is written (read by `/events` and the SSE `/stream`).
4. A stage may pause (`waiting_human`, `waiting_consent`), halt (scope, consent to an external provider), fail (provider error) or exhaust its token budget. In every case the row says where it stopped and `POST /resume` continues from there.

## Known shortcuts (search the code for `shortcut:`)

- In-memory BM25 index per process.
- Per-process rate limiter.
- Audit hash chain appended without a cross-process lock.
- Proceedings run in an API background task; `apps/worker` recovers anything left queued or stalled.
