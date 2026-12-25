# Precedent engine

## Corpus

20 Supreme Court judgments (the brief's research seeds, including both decisions where a seed name has two), each pinned in `legal_data/manifests/judgment_sources.json` by e-SCR path **and** neutral citation. Text is extracted page by page from the Court's own e-SCR PDF, fetched from the AWS Open Data mirror `indian-supreme-court-judgments`; the PDF's SHA-256 is recorded. Verification status is `official_text_via_mirror`: the Court's site search is CAPTCHA-protected and was not bypassed, so the PDFs were not re-fetched from sci.gov.in.

Stored per judgment: title, parties, SCR citation, neutral citation, CNR, court, decision date, disposal, bench (from the coram line when recognised), bench strength, page texts with SCR page numbers, treatment-language mentions, citation-graph edges.

**Not extracted:** ratio decidendi, obiter dicta, issues, party arguments, majority/dissent split. Doing that reliably needs a lawyer or a validated extraction step; the pages are shown instead.

## Retrieval

BM25 over pages, at most two pages per judgment, with `decided_before` and exclusion filters. No embeddings or reranker yet. Retrieval proposes candidates; similarity alone is never presented as applicability.

## Authority (`precedent_engine/authority.py`)

- Supreme Court → binding (Article 141), with the reminder that only the ratio binds.
- Other courts → binding only for the same State's forum, else persuasive (no such judgments are in the corpus yet).
- Two Supreme Court decisions said to conflict: the larger bench prevails whichever is later; equal benches → `conflicting`, needs a larger bench; unknown bench → `uncertain`.
- Named statutes since replaced (e.g. Consumer Protection Act, 1986) raise a review flag.
- `overruled` / `superseded` / `distinguishable` come only from `legal_data/manifests/treatments.json`, entries a lawyer has checked. **That file does not exist yet**, so no judgment is ever shown as overruled. Words like "overruled" found in a report are listed as leads with the page.
