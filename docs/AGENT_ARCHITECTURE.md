# Agents

The brief lists 16 roles. Each is implemented either as a model-backed agent or as deterministic code, whichever is right for the job. Nothing is a prompt just to raise the count.

| Role | Implemented as | Where | Input → output | May use |
|---|---|---|---|---|
| CourtClerk | code | `orchestration/runner.py` (`advance`) | proceeding row → next stage, events | database |
| ScopeGuard | code (fixed rules) | `security/scope_guard.py` | text → `ScopeDecision` | nothing |
| JurisdictionAgent | code (fixed rules + corpus lookups) | `jurisdiction_engine/rules.py` | case → forums, limitation, flags | statute corpus |
| Investigator | model | `s_facts` | neutral view → `Facts` | disclosed evidence |
| EvidenceVerifier | code | `evidence_engine/files.py` | bytes → type, hash, text, indicators | ClamAV, Tesseract |
| LegalResearcher | model (issues) + code (retrieval) | `s_issues`, `orchestration/research.py` | view → `Issues`; query → provisions | statute corpus |
| PrecedentResearcher | code | `precedent_engine/` | query → judgment pages + authority | judgment corpus |
| AdvocateA / AdvocateB | model | `s_openings`, `s_debate`, `s_closings` | view + own retrieval → `Opening`, `Challenges`, `Rebuttals`, `Closing` | disclosed evidence, own retrieval |
| CrossExaminer | model | `s_cross_exam` | view + transcript → `Questions` (answered only by people) | disclosed evidence |
| DebateModerator | code | `s_debate` | rounds, termination, repetition filter | database |
| NeutralJudge | model + guards | `s_judge`, `_guard` | view + own retrieval + transcript → `Assessment` | disclosed evidence, own retrieval |
| BiasAuditor | code + one model call | `s_bias` | transcript → procedural checks, label-swap test | — |
| ReviewJudge | model | `s_review` | record + assessment → `Review` | disclosed evidence, own retrieval |
| Mediator | code | `apps/api/ngj_api/resolution.py` | proposals, approvals, overlap check | settlement tables |
| CourtReporter | code | `orchestration/report.py` | checkpoint → report (JSON, MD, HTML, PDF) | database |
| StressTester | model | `s_stress` | findings → `StressTest` | disclosed evidence |

## Independence of the two advocates

- Separate prompts and separate model calls (run in parallel threads).
- Separate retrieval: each advocate's query is the issues plus its own party's statement.
- The same turn structure and the same output limits; token use per advocate is recorded and compared.
- Neither sees the judge's prompt or retrieval.

## Limits every model call is subject to

- Output must validate against a Pydantic schema (`debate_engine/schemas.py`); two repair attempts, then the call fails.
- Every reference in the output is checked (`debate_engine/validate.py`). Unknown evidence ids, provisions or judgments are removed and logged; prose naming an authority that is not in the corpus rejects the point.
- A per-proceeding token budget; exceeding it halts the run.
- Provider errors are never papered over: the stage fails and can be resumed.
