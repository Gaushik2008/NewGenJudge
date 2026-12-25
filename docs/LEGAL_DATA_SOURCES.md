# Legal data sources

## Statutes — implemented

Source: **India Code** (https://indiacode.gov.in), the Government of India's statute repository,
read through its public DSpace REST API (`/server/api/discover/search/objects`). No login,
CAPTCHA or access control is bypassed; the client sends one request a second with an
identifying User-Agent.

- `legal_data/manifests/statute_sources.json` pins each Act by India Code's own `act_id`.
- `scripts/ingest_statutes.py` copies each Act and its sections into `legal_data/statutes/<key>.json`.
  Section text is stored exactly as published (`source_html`) with a SHA-256, plus a plain-text
  rendering of the same words.
- `legal_data/manifests/statutes.lock.json` records each pack's SHA-256, provision count,
  source URL and retrieval time.
- `ngj.legal_engine.loader` refuses to load a pack that does not match the lock file.

Statute text is never produced by a model.

### What the source does not give us (known limits)

- **Commencement dates** are free text at source. They are parsed only when the whole value is
  one plain date. Staged commencements (for example the Consumer Protection Act, 2019) are kept
  verbatim and reported as `commencement_unverified`.
- **Amendment history per section** is not published as structured data. The corpus is the text
  as India Code showed it on the retrieval date; point-in-time text of an amended section is
  not available.
- **Schedules, Orders and Rules** (for example the First Schedule to the Code of Civil
  Procedure) are not in the section records and are not ingested.
- **Rules made under the Acts** and **State amendments** are not ingested.

### Not yet in the corpus

| Text | Why |
|---|---|
| The Constitution of India beyond 13 selected Articles | See "Constitution" below |
| Indian Evidence Act, 1872 | No CENTRAL record found on India Code; needs manual import |
| Tamil Nadu tenancy Act, 2017 | Two State records exist; the authoritative one has not been confirmed |

## Constitution — 13 selected Articles

India Code publishes "The Constitution of India in English 2026" as a PDF document (not as section records). `scripts/ingest_constitution.py` extracts Articles 13, 14, 19, 21, 32, 39A, 136, 137, 141, 142, 226, 227 and 300A from that PDF: it finds each Article by number and heading, removes page headers and footnotes, and writes `legal_data/constitution/selected-articles.json` with the PDF's SHA-256, the India Code handle, the PDF page of each Article and a checksum of each extract. Each extract was read against the PDF before it was committed. Footnotes on the same pages are kept separately as `page_footnotes`; they may belong to neighbouring Articles and are not presented as the Article's amendment history.

The rest of the Constitution is not in the corpus. A citation to an Article outside the 13 is reported as `not_in_corpus` (cannot be confirmed), not as invented.

## Judgments — 20 Supreme Court reports

Source: the Supreme Court's e-SCR reported judgments, read from the AWS Open Data mirror `indian-supreme-court-judgments` (public bucket, no credentials). Each judgment is pinned in `legal_data/manifests/judgment_sources.json` by its e-SCR path and by the neutral citation the official metadata must show. `scripts/ingest_judgments.py` reads only the tar headers of a year's archive to locate one PDF, fetches that PDF, records its SHA-256 and extracts text page by page with the SCR page number. PDFs are not committed; text packs and a lock file are.

The Court's own search (sci.gov.in) and the eCourts judgment portal are CAPTCHA-protected and were not automated. digiscr.sci.gov.in was unreachable from the development network. Verification status is therefore `official_text_via_mirror`.

No High Court, tribunal or consumer-commission decisions are ingested.

## Audit

`uv run python scripts/corpus_audit.py --live 60` writes docs/CORPUS_AUDIT.md: counts, integrity of every pack against its lock file, and a re-fetch of 60 random sections from India Code compared by checksum.
