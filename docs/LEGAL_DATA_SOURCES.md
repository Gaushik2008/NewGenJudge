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

## Judgments — 499 Supreme Court reports, 120 Madras High Court judgments

| Court | Source | Identifier pinned | Recorded as |
|---|---|---|---|
| Supreme Court of India | e-SCR reported judgments, from the AWS Open Data mirror `indian-supreme-court-judgments` (public, no credentials) | neutral citation and PDF SHA-256 | `mirror_sourced_official_reporter` |
| Madras High Court | court copies as served by eCourts, from the AWS Open Data mirror `indian-high-court-judgments` | CNR, decision date and PDF SHA-256 | `mirror_sourced_court_copy` |

How a single judgment is fetched without downloading a multi-gigabyte yearly archive: the Supreme Court archive's tar headers are walked once per year and cached; the High Court archive is searched by interpolation over its index (about 15 small range requests a judgment). PDFs are not committed; gzip text packs and one lock file per source are (`judgments.lock.json`, `judgments-hc.lock.json`).

**Verification limits.** The Supreme Court's own search (sci.gov.in), the eCourts judgment portal and the Madras High Court site are CAPTCHA-protected and were not automated; digiscr.sci.gov.in was unreachable. No document was therefore compared with the court's own copy, and none is labelled officially verified. The mirrors are published under the AWS Open Data programme and reproduce the courts' PDFs and metadata; that is provenance, not verification.

**Consumer commissions.** None. NCDRC and State commission decisions have no open bulk source that was found, and their sites were not automated.

**Manual import.** A reviewer who holds an official PDF can have it ingested with the same pack format; it would be recorded as `manual_import_unreviewed` until a review confirms it. No such import has been done, and there is no upload screen for it: it is a script-level path.

## State law — Tamil Nadu

- **Tamil Nadu Regulation of Rights and Responsibilities of Landlords and Tenants Act, 2017**: India Code publishes it only as PDFs. The English PDF there is a copy prepared by PRS Legislative Research carrying PRS's notice that its contents have not been independently verified; the other record is the Tamil text. `scripts/ingest_state_act_pdf.py` splits the English PDF into its 47 sections using the Act's own arrangement of sections and refuses to ingest if the arrangement and the body disagree. The pack records the source caveat. Commencement is "by notification"; the notification is not in the corpus, so the Act's status on any date is reported as unverified. The rules under the Act are not ingested.
- **Madras City Civil Court Act, 1892**: from India Code section records, like the central Acts.
- Tamil Nadu stamp and registration amendments, court-fee law and Madras High Court rules: **not ingested** (India Code has them, if at all, as PDFs that were not processed).

Adding another State is a pack plus an entry in `STATE_ACTS` (`orchestration/research.py`); nothing else changes.

## Amendment history

India Code prints a footnote under an amended section ("Subs. by Act 18 of 2018, s. 3, for section 10 (w.e.f. 1-10-2018)"). These are parsed into events: what was done, by which Act, from what date (`legal_engine/amendments.py`). The corpus has 919 events on 461 sections, 505 of them dated. India Code publishes only the consolidated text, so **the earlier wording of an amended section is not available**. A temporal query therefore answers one of: text applicable on that date; later-amended text only (earlier wording must be obtained elsewhere); amendment dates unknown; no amendment recorded.

## Audit

`uv run python scripts/corpus_audit.py --live 60` writes docs/CORPUS_AUDIT.md: counts, integrity of every pack against its lock file, and a re-fetch of 60 random sections from India Code compared by checksum.
