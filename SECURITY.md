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

## Hosted model credentials and data (26 December 2026)

- The NVIDIA key is read from `NGJ_LLM_API_KEY` or `NVIDIA_API_KEY` in the process environment. It is sent only as the Authorization header of calls to the configured endpoint, is never logged, and is not written to any file, report, trace or database by this code.
- For the benchmarks of 26 December the key was read, with the owner's permission, from another local project's environment file into the benchmark processes' environment. It was not copied into this repository or its `.env`, and `gitleaks` on the final tree is clean.
- Only synthetic cases and synthetic claims were sent to the hosted endpoint. For a real case, a hosted provider is blocked unless every party has given external-AI consent.
- A model that does not answer fails the run; no weaker model is substituted. A local model is labelled as offline in every report.

Scanner pass on the tree of 26 December (`secscan`): gitleaks clean, trivy clean; osv-scanner reports only the Pillow advisory assessed below. Findings not in the earlier recorded pass, none in code changed this round and none judged exploitable: `git rev-parse` started by name in two benchmark scripts (developer tools, fixed arguments); a non-cryptographic random generator used for sampling in two ingestion and audit scripts; a semgrep note that the nginx API location is not `internal` (it is the public reverse proxy, so it cannot be). These are the authors' readings, not an independent review.

## Security assessment (25 December 2026)

`tests/security/test_security_regressions.py` attacks each control: SQL-injection strings in every free-text and path input; script in titles, statements and uploaded HTML (served as text/plain with `nosniff` and a sandbox CSP; escaped in the HTML report); expired, logged-out, malformed and guessed session tokens; forged, escalated (`party_a`, `administrator`), duplicate and expired invitations; reviewer, mediator and lawyer roles attempting party actions; ids from another case used against one's own; registration and proceeding-start floods; secrets, emails and document contents in prompts, audit data and error bodies; oversized fields; CORS from a foreign origin; and an OpenAPI scan confirming no route accepts a URL to fetch.

Second pass (same day): cross-site request forgery (no cookie is ever set, and a cookie alone authorises nothing because sessions travel only in the Authorization header); work an upload or query can demand (PDF page cap, bounded query and quotation lengths, bounded page sizes, deeply nested JSON); the image formats behind the Pillow advisory (TIFF, GIF, BMP, WebP uploads refused); forged reviewer identity or qualification in a review request (ignored: both are taken from the session).

Result: **no critical or high-severity defect found**; all 24 security tests pass, along with the access-control, upload and prompt-injection tests elsewhere in the suite. Gaps closed during the assessments: proceeding starts were unlimited (now rate-limited) and an uploaded PDF could have any number of pages read (now capped at 300).

### The Pillow advisory (GHSA-rr9w-vmjp-9cg9, CVE-2026-137940)

It is a crash in `ImageMath` integer division on a crafted TIFF. No fixed version exists. Assessment: **not reachable in this application.** Pillow is present only because the PDF library depends on it. This project never imports Pillow, never opens an image with it (OCR is done by the Tesseract binary on PNG and JPEG only; TIFF uploads are refused by content sniffing), never calls `ImageMath`, and the report generator embeds no images. A test asserts each of those facts and will fail if any stops being true. Residual risk: a future change that embeds user images in a PDF would bring Pillow onto the path of untrusted input; the test is the guard. The scanner finding is left visible, not suppressed.

This is a self-assessment by the authors with automated tests. It is not an independent penetration test.

## Scanner results (final tree, 25 December 2026, `secscan`)

- gitleaks: clean (public legal data and tests are allow-listed; their `"key": "<case-id>"` fields were false positives).
- trivy (Docker and Compose files): clean.
- osv-scanner (Python and front-end lockfiles): one medium advisory with no fixed version, in `pillow` (pulled in by the PDF library): GHSA-rr9w-vmjp-9cg9, assessed above as not reachable. No front-end advisories.
- semgrep: no findings in application code. Open advisories: no dependency cooldown configured for uv; three style warnings in `benchmarks/run.py`.
- ruff security rules: seeded `random` and `git` subprocess calls in `benchmarks/run.py` (not security-relevant), and the two fixed-argument `subprocess` calls for ClamAV and Tesseract.

## Not done

- No independent penetration test or security review.
- Rate limiting and the audit chain are per-process (see `shortcut:` notes); run one API process or add a shared store first.
- No encryption at rest beyond what the host provides; no expiring signed download links (a live session is required instead); no backup or restore procedure.
- The reviewer workspace records a reviewer's self-declared qualification. Nothing verifies it; anyone with an account can declare one. Reviews are therefore evidence of what a named account recorded, not of professional sign-off.
- Session tokens are kept in the browser's `sessionStorage`, so a cross-site scripting bug in the front end would expose them; the CSP is the mitigation.

## Third pass (25 December 2026, retrieval and review changes)

`secscan` was run again after the changes to search, the support checks and the review endpoint (new `checks` field on replay-packet reviews, validated against a fixed list server-side). Result unchanged from the second pass: gitleaks clean, trivy clean, the same Pillow advisory from osv-scanner (assessed above), and the same classes of semgrep and ruff-security notes on scripts and the two reviewed `subprocess` calls. No new finding. The lexicon file is read from the repository, never from user input; query text reaches only regular expressions compiled from that file.
