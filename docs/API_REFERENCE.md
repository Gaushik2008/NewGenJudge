# API reference

Generated from the running application's OpenAPI schema by `scripts/gen_api_reference.py`. Interactive version: `/docs` on the API server.

All routes except `/health`, `/ready`, `/auth/register`, `/auth/login` and the public legal library (`/legal/*`) need `Authorization: Bearer <token>`. A case or proceeding you are not a member of returns 404.

## Legal library

| Route | What it does |
|---|---|
| `GET /legal/acts` | List Acts |
| `GET /legal/acts/{key}/provisions` | List Provisions |
| `GET /legal/acts/{key}/provisions/{number}` | Get Provision |
| `GET /legal/acts/{key}/status` | Act Status |
| `GET /legal/evidence-law` | Evidence Law |
| `GET /legal/search` | Search |
| `POST /legal/citations/verify` | Verify Citations |
| `GET /legal/judgments` | List Judgments |
| `GET /legal/judgments/search` | Search Judgments |
| `GET /legal/judgments/{key}` | Get Judgment |
| `GET /legal/judgments/{key}/pages/{scr_page}` | Judgment Page |
| `GET /legal/judgments/{a}/versus/{b}` | Which of two Supreme Court decisions prevails if they truly conflict (bench strength rule). |
| `GET /legal/timeline` | Legal Knowledge Timeline: the corpus as it stood on a date. |
| `GET /legal/corpus` | Corpus Status |

## Accounts

| Route | What it does |
|---|---|
| `POST /auth/register` | Register |
| `POST /auth/login` | Login |
| `POST /auth/logout` | Logout |
| `GET /auth/me` | Me |
| `DELETE /auth/me` | Closes the account: personal details are erased and every session is revoked. Case records the user was party to remain until the case itself is deleted, because the other party has an interest in them. |

## Cases

| Route | What it does |
|---|---|
| `POST /scope/check` | Scope Check |
| `POST /cases` | Create Case |
| `GET /cases` | List Cases |
| `GET /cases/{case_id}` | Get Case |
| `DELETE /cases/{case_id}` | Deleted at once while only Party A is on the case; once Party B has joined, both must ask. |
| `POST /cases/{case_id}/invitations` | Invite |
| `POST /invitations/accept` | Accept |
| `POST /cases/{case_id}/consent` | Consent |
| `DELETE /cases/{case_id}/members/{user_id}` | Revoke |
| `POST /cases/{case_id}/submissions` | Submit |
| `GET /cases/{case_id}/submissions` | Submissions |
| `GET /cases/{case_id}/audit` | Audit Trail |

## Evidence

| Route | What it does |
|---|---|
| `POST /cases/{case_id}/evidence` | Upload |
| `GET /cases/{case_id}/evidence` | List Evidence |
| `GET /cases/{case_id}/evidence/{evidence_id}` | Get Evidence |
| `GET /cases/{case_id}/evidence/{evidence_id}/file` | Download |
| `POST /cases/{case_id}/evidence/{evidence_id}/disclose` | Disclose |
| `POST /cases/{case_id}/evidence/{evidence_id}/stance` | The opposing side says whether it accepts the document as genuine. Only a human party can do this; no agent ever answers for a party. |
| `GET /cases/{case_id}/chronology` | Chronology |
| `GET /cases/{case_id}/graph` | Case Graph |
| `POST /calculations/interest` | Interest |

## Proceedings

| Route | What it does |
|---|---|
| `POST /cases/{case_id}/proceedings` | Start |
| `GET /cases/{case_id}/proceedings` | List Proceedings |
| `GET /proceedings/{proceeding_id}` | Get |
| `GET /proceedings/{proceeding_id}/arguments` | Arguments |
| `GET /proceedings/{proceeding_id}/events` | Events |
| `GET /proceedings/{proceeding_id}/stream` | Server-Sent Events. Ends when the proceeding stops or pauses. |
| `POST /proceedings/{proceeding_id}/answers` | Only a person on the side that was asked can answer. Agents never answer for a party. |
| `POST /proceedings/{proceeding_id}/resume` | Resume |
| `POST /proceedings/{proceeding_id}/cancel` | Cancel |
| `POST /proceedings/{proceeding_id}/what-if` | A separate hypothetical run. The original proceeding and the case record are not touched. |
| `POST /proceedings/{proceeding_id}/reconsider` | Reconsider |
| `GET /proceedings/{proceeding_id}/report` | Report |
| `GET /proceedings/{proceeding_id}/report/verify` | Verify Report |
| `GET /replay` | Replay List |
| `POST /replay/{key}` | Replay Start |
| `GET /proceedings/{proceeding_id}/replay` | The reveal. Available only once the replay has finished. |

## Resolution

| Route | What it does |
|---|---|
| `POST /cases/{case_id}/calculations` | Add Calculation |
| `GET /cases/{case_id}/calculations` | List Calculations |
| `POST /cases/{case_id}/settlements` | Propose |
| `GET /cases/{case_id}/settlements` | List Settlements |
| `POST /cases/{case_id}/settlements/{settlement_id}/decision` | Recorded as accepted only when a party from each side has explicitly approved. |
| `POST /cases/{case_id}/settlements/{settlement_id}/obligations/{obligation_id}` | The side that owes the obligation marks it done; the other side confirms it. |
| `PUT /cases/{case_id}/settlement-range` | Party A: the least you would accept. Party B: the most you would pay. Private. |
| `GET /cases/{case_id}/settlement-zone` | Whether the two private limits overlap. Neither figure is revealed. |

## Service

| Route | What it does |
|---|---|
| `GET /health` | Health |
| `GET /ready` | Ready |
