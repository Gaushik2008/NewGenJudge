# Evidence and the case graph

## Intake (`evidence_engine/files.py`)

1. Size limit 15 MB. Type decided by magic bytes, not by name or client header: PDF, PNG, JPEG, UTF-8 text. Everything else is refused.
2. SHA-256 computed; file stored under `storage/<case id>/<sha256>`. The user's filename is sanitised and kept only as a label.
3. ClamAV scan when installed (`clean` / `infected` → rejected / `not_scanned`). The status is shown; a scan is never claimed that did not run.
4. Text: PDF text layer, plain text, or Tesseract OCR for images (flagged as OCR).
5. Dates (Indian day-first forms, ISO, written months) and rupee amounts extracted with the surrounding snippet.
6. Indicators recorded, e.g. "PDF modified after creation" with the caveat that this is common and not proof of tampering.

## Integrity and custody

- Every download recomputes the hash; a mismatch returns an error and writes an `evidence.integrity_failure` audit event.
- Upload, download, disclosure and stance changes are audit events in a hash chain.
- A hash shows a file is unchanged since upload. It does not show the contents are true or that the document would be admissible. The API says this on every evidence record.

## Disclosure

Evidence is either disclosed or visible to the submitting side only. Undisclosed evidence is absent from lists, detail, download, chronology and graph for the other side, and from every agent prompt.

## Graph (`evidence_engine/graph.py`)

Node types: party, claim, counterclaim, fact, allegation, document, fragment, obligation, issue, provision, precedent, argument, rebuttal, finding, remedy.
Relations: supports, contradicts, refutes, establishes, disputes, requires, interprets, distinguishes, supersedes, cites, depends_on, unresolved.

Both sets are closed; an unknown type or relation, a self-edge, or an edge across cases is refused. Currently populated automatically: parties, documents, issues, facts/allegations, arguments and rebuttals, with `supports`, `cites`, `refutes` and `disputes` edges. Provision, precedent, finding and remedy nodes are defined but not yet written by the pipeline.

Not implemented: automatic contradiction detection between documents beyond what the Investigator model reports.
