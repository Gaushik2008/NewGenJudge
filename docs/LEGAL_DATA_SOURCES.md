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
| Constitution of India | No CENTRAL record on India Code; needs manual import from the Legislative Department text |
| Indian Evidence Act, 1872 | No CENTRAL record found on India Code; needs manual import |
| Tamil Nadu tenancy Act, 2017 | Two State records exist; the authoritative one has not been confirmed |

## Judgments

Not started. See PROGRESS.md.
