# Precedent engine

Exact counts are in CORPUS_AUDIT.md (written by `scripts/corpus_audit.py`).

## Corpus and where it comes from

| Source | What | Status recorded | How selected |
|---|---|---|---|
| Supreme Court e-SCR reports via the AWS Open Data mirror `indian-supreme-court-judgments` | 499 reports: 20 research seeds from the brief plus 479 from 2017–2020 | `mirror_sourced_official_reporter` | Seeds pinned by hand; the rest by a filter on the headnote: civil subject matter this system covers, and more civil than criminal keywords (`scripts/expand_sc_corpus.py`) |
| Madras High Court court copies via the AWS Open Data mirror of eCourts `indian-high-court-judgments` | 120 judgments from 2019 | `mirror_sourced_court_copy` | Civil case types only (second appeals, appeal suits, civil revisions, original-side appeals, civil suits), disposed on merits, with covered subject matter in the text (`scripts/ingest_high_court.py`) |
| Manual import of an official PDF | none yet | would be `manual_import_unreviewed` | — |

Every judgment is pinned by an identifier the source itself publishes (neutral citation for the Supreme Court, CNR for the High Court) and by the SHA-256 of its PDF. Duplicates are refused by citation and by hash. Nothing is labelled officially verified: both courts' own search pages are CAPTCHA-protected and were not automated, so no document was compared with the court's copy. `officially_verified` is reserved for a document a reviewer has compared and recorded.

Consumer commissions (NCDRC and State commissions): **none ingested**. No lawful bulk source was found and their sites were not automated.

## Structure read from each judgment (by rule, no model)

- **Pages** with the reporter's page number (Supreme Court) or the PDF page (High Court).
- **Numbered paragraphs exactly as printed**, including sub-paragraphs such as 3.6. Numbering starts after the headnote, so the reporter's own numbering is not mistaken for the judgment's. A judgment in which no run of at least five consecutive numbers is found has none, and is cited by page and text span. Paragraph numbers are never invented.
- **Quotation location**: exact after normalising whitespace and line-break hyphens, or near (at least 92% of the words in order) for scanned reports, or not found.
- **Reporter's headnote** (Supreme Court): the summary before "HELD", each holding after it with the reporter's own page pinpoints, and treatment notes such as "…, relied on." Each holding is stored as `reporter_headnote_holding` with `review_status: unreviewed`.

## What "ratio decidendi" means here

Nothing in the system is asserted to be a ratio. What is stored is what the official reporter wrote under "HELD". That separates what the Court held from what counsel submitted (the reporter does that), but it is an editor's summary, it can paraphrase, and it does not separate ratio from obiter or majority from dissent. Party submissions, obiter dicta, procedural history and separate or dissenting opinions are **not extracted** as separate fields. A reviewer can approve, dispute or correct each holding in the reviewer workspace; until then it is shown as unreviewed.

## Subsequent treatment

Treatment notes in reporter headnotes are parsed with their passage: followed, applied, relied on, approved, affirmed, explained, distinguished, referred to, overruled, disapproved, doubted, reversed, not followed, limited. A note is linked to a corpus judgment only when the citation itself resolves.

- A judgment with an adverse note (overruled, reversed, disapproved, per incuriam, not followed, doubted, limited) becomes `uncertain` and is flagged. It is **not** called overruled: the note is machine-extracted from a headnote and needs a reviewer.
- A judgment nobody in the corpus discusses is shown as "subsequent treatment unknown".
- Coverage is partial by construction: 14 of 619 corpus judgments have any treatment recorded. A case can have been overruled by a judgment that is not here. Later disagreement that the reporter did not label as treatment is not inferred.

## Authority rules (`precedent_engine/authority.py`)

- Supreme Court: binding on all courts, quoting Article 141 from the corpus; only the ratio binds.
- Between two Supreme Court decisions said to conflict: the larger bench prevails whichever is later; equal benches are `conflicting` and need a larger bench; unknown bench is `uncertain`.
- High Court: binding for courts in its own State (Madras High Court for Tamil Nadu), persuasive elsewhere; a single judge is bound by a Division Bench of the same court.
- A named statute since replaced (for example the Consumer Protection Act, 1986) raises a review flag.

## Retrieval

BM25 over pages with an inverted index, at most two pages per judgment, with decided-before and exclusion filters. Optional fusion with cached embeddings exists and is off unless configured. Measured quality is in BENCHMARK_REPORT.md; it is modest.
