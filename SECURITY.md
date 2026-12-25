# Security

Legal documents are sensitive. Report a vulnerability privately through GitHub's "Report a vulnerability" (Security tab) on this repository; please do not open a public issue.

Do not commit secrets, API keys or private case documents. `var/`, `storage/` and `.env` are git-ignored for that reason.

## Controls in place (each has tests unless noted)

| Area | Control |
|---|---|
| Passwords | Argon2id; minimum 10 characters |
| Sessions | Opaque random tokens, SHA-256 hashed at rest, 12-hour life, revocable; sent as a bearer header (no cookies, so no CSRF surface) |
| Login | Rate limited per address; same error for unknown email and wrong password |
| Authorization | Checked on the server for every case, evidence, proceeding, report and settlement route; non-members get 404; roles limit what members can do |
| Invitations | Random token, hashed at rest, bound to the invited email, single use, 14-day expiry |
| Uploads | 15 MB limit; type decided by content; only PDF, PNG, JPEG, text; stored by hash, never by user-supplied path; ClamAV scan when installed (checked by hand, not in the suite) |
| Downloads | Hash re-verified; `nosniff` and a sandboxing CSP on the response |
| Injection | SQL only through SQLAlchemy parameters; no HTML from users or sources is rendered unescaped; outbound fetches go only to fixed hosts in ingestion scripts (no user-supplied URLs, so no SSRF surface) |
| Prompt injection | Evidence is fenced and declared untrusted; more importantly, every reference a model emits is checked, so injected instructions cannot create an accepted citation or evidence link |
| Agents | No tools at all: agents cannot read files, call URLs or write to the database. They return structured text that code validates |
| Confidentiality | No agent prompt contains confidential submissions, undisclosed evidence or settlement ranges |
| External AI | Blocked unless every party consents |
| Audit | Hash-chained events; tampering is detectable (`verify_chain`) |
| Headers | `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `no-store`, restrictive CSP; CORS limited to configured origins |
| Supply chain | CI actions pinned to commit SHAs; lockfiles committed |

## Security assessment (25 December 2026)

`tests/security/test_security_regressions.py` attacks each control: SQL-injection strings in every free-text and path input; script in titles, statements and uploaded HTML (served as text/plain with `nosniff` and a sandbox CSP; escaped in the HTML report); expired, logged-out, malformed and guessed session tokens; forged, escalated (`party_a`, `administrator`), duplicate and expired invitations; reviewer, mediator and lawyer roles attempting party actions; ids from another case used against one's own; registration and proceeding-start floods; secrets, emails and document contents in prompts, audit data and error bodies; oversized fields; CORS from a foreign origin; and an OpenAPI scan confirming no route accepts a URL to fetch.

Result: **no critical or high-severity defect found**; all 15 tests pass, along with the earlier access-control, upload and prompt-injection tests. One gap was closed during the assessment: proceeding starts were unlimited and are now rate-limited.

This is a self-assessment by the authors with automated tests. It is not an independent penetration test.

## Scanner results (final tree, 25 December 2026, `secscan`)

- gitleaks: clean (public legal data and tests are allow-listed; their `"key": "<case-id>"` fields were false positives).
- trivy (Docker and Compose files): clean.
- osv-scanner (Python and front-end lockfiles): one medium advisory with no fixed version, in `pillow` (pulled in by the PDF library): GHSA-rr9w-vmjp-9cg9. No front-end advisories.
- semgrep: no findings in application code. Open advisories: no dependency cooldown configured for uv; three style warnings in `benchmarks/run.py`.
- ruff security rules: seeded `random` and `git` subprocess calls in `benchmarks/run.py` (not security-relevant), and the two fixed-argument `subprocess` calls for ClamAV and Tesseract.

## Not done

- No independent penetration test or security review.
- Rate limiting and the audit chain are per-process (see `shortcut:` notes); run one API process or add a shared store first.
- No encryption at rest beyond what the host provides; no expiring signed download links (a live session is required instead); no backup or restore procedure.
- Session tokens are kept in the browser's `sessionStorage`, so a cross-site scripting bug in the front end would expose them; the CSP is the mitigation.
