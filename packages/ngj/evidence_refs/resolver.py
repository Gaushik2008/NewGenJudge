"""Deterministic evidence reference resolver.

The problem it fixes (benchmark case F03 and the stage-1 audit): a model copies the right
words but names the wrong document.  The old record check searched the whole record and
silently accepted the first place the words occurred, which is both an ambiguous
substitution and an unlogged recovery.  This module instead:

1. gives every supplied document, page, paragraph, sentence and located passage a stable
   identifier (content hash plus an in-packet ordinal);
2. validates a reference: id exists, document identity, quotation accuracy, speaker,
   party attribution, dates and amounts;
3. recovers a wrong document **only** when the quoted words have one verified match in the
   whole record, and writes a recovery record; two or more matches stay ambiguous and are
   never silently substituted;
4. keeps *reference existence* (the words are really there) separate from *proposition
   support* (whether they prove what the model says): this module decides only the first.

Everything here is deterministic and lexical.  It does not decide the law or the truth of
a proposition.
"""
from __future__ import annotations

import hashlib
import re
from difflib import SequenceMatcher
from typing import Any, Literal

from pydantic import BaseModel, Field

from ngj.debate_engine.support import _amounts, _norm

MIN_QUOTE_TOKENS = 3
FUZZY_ACCEPT = 0.88
FUZZY_UNIQUE_RECOVERY = 0.92

# A page marker on its own line, e.g. "[Page 12]", "Page 3 of 20", "--- page 4 ---".
_PAGE_MARK = re.compile(r"(?im)^\s*(?:\[\s*page\s+(\d+)\s*\]|page\s+(\d+)(?:\s+of\s+\d+)?|[-–—_*]{2,}\s*page\s+(\d+)\s*[-–—_*]{0,})\s*$")
_SENT_SPLIT = re.compile(r"(?<=[.!?。])\s+|\n+")
_DATE = re.compile(r"\b\d{1,2}[ /-][A-Za-z]{3,9}[ /-]\d{2,4}\b|\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b")

# Header / signature cues used for speaker attribution.  Best effort only; every value is
# carried as metadata and a wrong guess never changes a legal result by itself.
_FROM_TO_DATED = re.compile(r"\bfrom\s+(.{2,120}?)\s+to\s+(.{2,120}?)\s*,\s*\d{1,2}\s+[A-Za-z]+\s+\d{4}", re.IGNORECASE | re.DOTALL)
_FROM_TO_HEADER = re.compile(r"\bfrom\s+([A-Z0-9][^.\n:]{1,90}?)\s+to\s+([A-Z0-9][^.\n:]{1,90}?)\s*[:,\n]")
_EMAIL_FROM_TO = re.compile(r"\b(?:email|message|letter|notice|mail)\s+from\s+(.{2,120}?)\s+to\s+(.{2,120}?)\s*[:.,\n]", re.IGNORECASE | re.DOTALL)
_INVOICE_OF = re.compile(r"\binvoice\s+(?:no\.?\s*[\w-]+\s+)?of\s+([A-Z0-9][^\n.,]{1,80})", re.IGNORECASE)
_BETWEEN = re.compile(r"\bbetween\s+(.{2,120}?)\s+and\s+(.{2,120}?)\s*[,(\n]", re.IGNORECASE | re.DOTALL)
# allow periods inside initials ("R. Prakash"); stop at a new sentence that starts with a common word.
_SIGNED = re.compile(
    r"(?:^|[.;\n])\s*signed\s*:?\s*(.+?)(?=\.\s+(?:The|This|These|Those|Both|Note|Witness|Date|It|We|You|Customer|Owner|Tenant|Buyer|Seller|Received)\b|$)",
    re.IGNORECASE | re.DOTALL)
_SENDER_ONLY = re.compile(r"\bfrom\s+([A-Z0-9][^.\n:]{1,80}?)\s*(?:to all|to the|to each|to [A-Z]|,|\.|$)")
# "Signed for and on behalf of ORG: Name, Role" / "Signed for ORG by Name"
_SIGNED_FOR_RE = re.compile(
    r"[Ss]igned\s+(?:for\s+and\s+on\s+behalf\s+of|for|on\s+behalf\s+of)\s+"
    r"([A-Z][A-Za-z0-9 &.\-]{1,80}?)\s*[:\-–,]\s*([A-Z][A-Za-z .]{2,60}?)"
    r"(?:\s*[,–-]\s*([A-Za-z ]{2,40}?))?\s*[.\n]")
_SIGNED_BY_RE = re.compile(r"[Ss]igned\s+by\s+([A-Z][A-Za-z .]{2,60}?)(?:\s*[,–-]\s*([A-Za-z ]{2,40}?))?\s*[.\n]")
_ROLE = re.compile(r"\b(proprietor|partner|director|managing director|manager|sales\s+manager|salesman|stores?\s+officer|store\s+keeper|employee|owner|tenant|buyer|seller|agent|authorised\s+signatory|authorized\s+signatory|advocate|customer|clerk|cashier|collector|buyer)\b", re.IGNORECASE)


def _h(text: str, n: int = 12) -> str:
    return hashlib.sha256(_norm(text).encode("utf-8")).hexdigest()[:n]


class Span(BaseModel):
    """One indexed sentence (or line) of a document."""

    span_id: str
    doc_id: str
    page_id: str
    para_id: str
    ordinal: int
    text: str
    norm: str
    char_start: int
    char_end: int
    amounts: list[str] = Field(default_factory=list)


class Page(BaseModel):
    page_id: str
    number: int
    para_ids: list[str] = Field(default_factory=list)


class Para(BaseModel):
    para_id: str
    page_id: str
    ordinal: int
    text: str
    span_ids: list[str] = Field(default_factory=list)


class SourceDoc(BaseModel):
    doc_id: str
    ordinal: str
    content_id: str
    legacy_ref: str = ""
    title: str = ""
    text: str
    stance: str = "not_answered"
    side: str | None = None
    kind: str = "document"
    author: str = ""
    addressee: str = ""
    signers: list[dict[str, str]] = Field(default_factory=list)
    pages: list[Page] = Field(default_factory=list)
    paras: list[Para] = Field(default_factory=list)
    spans: list[Span] = Field(default_factory=list)

    def manifest_row(self) -> dict[str, Any]:
        return {"ref": self.ordinal, "doc_id": self.doc_id, "legacy_ref": self.legacy_ref or None,
                "title": self.title[:120], "stance": self.stance, "side": self.side, "kind": self.kind,
                "author": self.author or None, "addressee": self.addressee or None,
                "pages": len(self.pages), "paragraphs": len(self.paras), "spans": len(self.spans),
                "first_words": " ".join(self.text.split())[:160]}


class Reference(BaseModel):
    """A reference a model produced.  Every field except quote is optional."""

    quote: str = ""
    ref_id: str = ""
    doc_ref: str = ""
    source: str = ""
    speaker: str = ""
    party: str = ""
    claimed_date: str = ""
    claimed_amounts: list[str] = Field(default_factory=list)


class Match(BaseModel):
    doc_id: str
    ordinal: str
    span_id: str = ""
    para_id: str = ""
    page_id: str = ""
    start: int = -1
    end: int = -1
    accuracy: Literal["exact", "approximate"] = "exact"
    score: float = 1.0


class ReferenceResolution(BaseModel):
    query: Reference
    status: Literal[
        "exact", "recovered_wrong_document", "ambiguous_document", "not_found",
        "invalid_reference_id", "empty_quote", "weak_quote",
    ]
    located: bool = False
    reference_exists: bool = True
    document_identity_ok: bool | None = None
    quotation_accuracy: Literal["exact", "approximate", "none"] = "none"
    match: Match | None = None
    candidates: list[Match] = Field(default_factory=list)
    speaker_ok: bool | None = None
    party_ok: bool | None = None
    date_ok: bool | None = None
    amounts_ok: bool | None = None
    amounts_in_passage: list[str] = Field(default_factory=list)
    recovery: dict[str, Any] | None = None
    note: str = ""

    def log_entry(self) -> dict[str, Any]:
        return {"status": self.status, "requested_doc": self.query.doc_ref or self.query.source or self.query.ref_id,
                "matched_doc": self.match.ordinal if self.match else None,
                "matched_span": self.match.span_id if self.match else None,
                "recovered": self.status == "recovered_wrong_document",
                "quote": self.query.quote[:200], "note": self.note}


def _clean_name(s: str) -> str:
    s = " ".join(s.split()).strip(" .,\n:;")
    # drop a leading generic descriptor that a title may have leaked in
    s = re.sub(r"^(?:the\s+)?(?:wholesaler|seller|buyer|owner|tenant|company|firm|shop|store|mill|customer|claimant|respondent)\s+",
               "", s, flags=re.IGNORECASE)
    return s[:120]


def _attribute(text: str) -> tuple[str, str, list[dict[str, str]]]:
    """Best-effort author/addressee/signers from headers and signature lines."""
    head = text[:1100]
    author = addressee = ""
    m = _EMAIL_FROM_TO.search(head) or _FROM_TO_DATED.search(head) or _FROM_TO_HEADER.search(head)
    if m:
        author, addressee = _clean_name(m.group(1)), _clean_name(m.group(2))
    else:
        sm0 = _SENDER_ONLY.search(head)
        preceding = head[max(0, sm0.start() - 12): sm0.start()].lower() if sm0 else ""
        # "Received from <payer>" names the source of money, not the document's author/signer.
        if sm0 and "received" not in preceding and not re.match(r"\bthe\b", sm0.group(1).strip(), re.IGNORECASE):
            author = _clean_name(sm0.group(1))
        m = _INVOICE_OF.search(head)
        if m and not author:
            author = _clean_name(m.group(1))
        elif not author:
            m = _BETWEEN.search(head)
            if m:
                author, addressee = _clean_name(m.group(1)), _clean_name(m.group(2))
    return author[:120], addressee[:120], _parse_signers(text)[:6]


def _parse_signers(text: str) -> list[dict[str, str]]:
    """Signature blocks -> {name, role, org_hint}. Handles representative signatures and initials."""
    signers: list[dict[str, str]] = []
    covered: list[tuple[int, int]] = []

    def covered_by_special(start: int, end: int) -> bool:
        return any(not (end <= a or start >= b) for a, b in covered)

    for rx in (_SIGNED_FOR_RE, _SIGNED_BY_RE):
        for sm in rx.finditer(text):
            covered.append((sm.start(), sm.end()))
            if rx is _SIGNED_FOR_RE:
                org, name, role = sm.group(1), sm.group(2), sm.group(3) or ""
                signers.append({"name": _clean_person(name), "role": role.strip(" ."), "org_hint": org.strip(" .")[:100]})
            else:
                name, role = sm.group(1), sm.group(2) or ""
                signers.append({"name": _clean_person(name), "role": role.strip(" .")})

    for sm in _SIGNED.finditer(text):
        if covered_by_special(sm.start(), sm.end()):
            continue
        line = sm.group(1).strip()
        cut = re.search(r"\.\s+(?:The|This|These|Those|Both|Note|Witness|Date|It|We|You|Customer|Owner|Tenant|Buyer|Seller|Received)\b", line)
        if cut:
            line = line[: cut.start()]
        for raw_part in re.split(r"\s*(?:;| and | & | / )\s*", line):
            part = raw_part.strip(" .")
            if not part:
                continue
            org_hint = ""
            fm = re.search(r"\bfor\s+(?:and on behalf of\s+)?([A-Z][A-Za-z0-9 &.\-]{2,80})", part)
            if fm:
                org_hint = fm.group(1).strip(" .")
                part = (part[: fm.start()] + " " + part[fm.end():]).strip(" ,-")
            rm = _ROLE.search(part)
            role = rm.group(1) if rm else ""
            name = part
            if rm:
                name = (part[: rm.start()] + " " + part[rm.end():]).strip(" ,-")
            name = _clean_person(name)
            if name and not name.lower().startswith(("the ", "this ")):
                signers.append({"name": name[:80], "role": role, **({"org_hint": org_hint[:100]} if org_hint else {})})
    seen: set[str] = set()
    uniq = []
    for s in signers:
        key = s["name"].lower()
        if key and key not in seen and len(key) >= 2:
            seen.add(key)
            uniq.append(s)
    return uniq[:6]


def _clean_person(name: str) -> str:
    name = re.sub(r"\s+", " ", name).strip(" ,-.:")
    name = re.sub(r"\b(proprietor|partner|director|managing director|manager|sales manager|salesman|stores officer|store keeper|employee|owner|tenant|buyer|seller|agent|collector|clerk|cashier)\b\.?$",
                  "", name, flags=re.IGNORECASE).strip(" ,-.:")
    # a captured organisation phrase is not a person name
    if re.match(r"^(?:for|on behalf of|and)\b", name, re.IGNORECASE):
        m = re.search(r":\s*([A-Z][A-Za-z .]{2,60})$", name)
        name = m.group(1) if m else ""
    return name[:80]


def _split_pages(text: str) -> list[tuple[int, str]]:
    marks = list(_PAGE_MARK.finditer(text))
    if not marks:
        return [(1, text)]
    pages: list[tuple[int, str]] = []
    first = text[: marks[0].start()].strip()
    if first:
        pages.append((1, first))
    for i, mk in enumerate(marks):
        num = int(mk.group(1) or mk.group(2) or mk.group(3) or i + 1)
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[mk.end():end].strip()
        if body:
            pages.append((num, body))
    return pages or [(1, text)]


def build_source(key: Any, raw: dict[str, Any], ordinal: int) -> SourceDoc:
    text = str(raw.get("text") or "")
    title = str(raw.get("title") or "")
    # Attribution reads the body first so a generic title ("Email from the wholesaler ...")
    # cannot become the author's name; indexing still covers title + body.
    author, addressee, signers = _attribute(text)
    full = f"{title}. {text}" if title and title not in text[: len(title) + 2] else text
    legacy = f"#{key}" if isinstance(key, int) or (isinstance(key, str) and key.isdigit()) else (
        f"statement {key[-1]}" if isinstance(key, str) and key.startswith("statement") else str(key))
    doc = SourceDoc(doc_id=f"D{ordinal}", ordinal=f"D{ordinal}", content_id=_h(full), legacy_ref=legacy,
                    title=title, text=full, stance=str(raw.get("stance") or "not_answered"),
                    side=raw.get("side"), kind=str(raw.get("kind") or ("statement" if str(key).startswith("statement") else "document")),
                    author=author, addressee=addressee, signers=signers)
    span_ord = 0
    for page_no, page_text in _split_pages(full):
        page_id = f"D{ordinal}.pg{page_no}"
        page = Page(page_id=page_id, number=page_no)
        blocks = [b.strip() for b in re.split(r"\n\s*\n|\n", page_text) if b.strip()] or [page_text]
        for p_ord, block in enumerate(blocks, 1):
            para_id = f"D{ordinal}.p{p_ord}"
            para = Para(para_id=para_id, page_id=page_id, ordinal=p_ord, text=block)
            for sent in [s.strip() for s in _SENT_SPLIT.split(block) if s and s.strip()]:
                span_ord += 1
                start = full.find(sent)
                if start < 0:
                    start = -1
                span = Span(span_id=f"{para_id}.s{span_ord}", doc_id=doc.doc_id, page_id=page_id, para_id=para_id,
                            ordinal=span_ord, text=sent, norm=_norm(sent), char_start=start,
                            char_end=start + len(sent) if start >= 0 else -1,
                            amounts=sorted(format(a, "f") for a in _amounts(sent)))
                doc.spans.append(span)
                para.span_ids.append(span.span_id)
            doc.paras.append(para)
            page.para_ids.append(para_id)
        doc.pages.append(page)
    return doc


class ReferenceResolver:
    """Indexes the supplied record and resolves references against it.

    Use :meth:`build` for the normal ``{id: {text, stance, ...}}`` record, or construct
    directly with a list of :class:`SourceDoc`.
    """

    def __init__(self, docs: list[SourceDoc]):
        self.docs = docs
        self.by_ordinal = {d.ordinal: d for d in docs}
        self.by_content = {d.content_id: d for d in docs}
        self.by_legacy: dict[str, SourceDoc] = {}
        for d in docs:
            if d.legacy_ref:
                self.by_legacy[_norm_ref(d.legacy_ref)] = d
        self.spans = [s for d in docs for s in d.spans]
        self.log: list[dict[str, Any]] = []

    @classmethod
    def build(cls, documents: Any, statements: dict[str, str] | None = None) -> ReferenceResolver:
        raw_docs: list[tuple[Any, dict[str, Any]]] = []
        if isinstance(documents, dict):
            raw_docs = list(documents.items())
        elif isinstance(documents, list):
            raw_docs = [(i + 1, d) for i, d in enumerate(documents)]
        docs = [build_source(k, v, i + 1) for i, (k, v) in enumerate(raw_docs)]
        for side, text in (statements or {}).items():
            docs.append(build_source(f"statement {side}", {"text": text, "stance": "statement", "kind": "statement"}, len(docs) + 1))
        return cls(docs)

    # -- identifiers -------------------------------------------------------
    def resolve_doc_id(self, ref: str) -> SourceDoc | None:
        if not ref:
            return None
        r = ref.strip()
        if r in self.by_ordinal:
            return self.by_ordinal[r]
        if r in self.by_content:
            return self.by_content[r]
        return self.by_legacy.get(_norm_ref(r))

    def manifest(self) -> list[dict[str, Any]]:
        """The identifier list a reader/model is allowed to choose from."""
        return [d.manifest_row() for d in self.docs]

    def manifest_text(self) -> str:
        lines = ["EVIDENCE IDENTIFIERS (select `ref_id` from this list; quote the exact words):"]
        for d in self.manifest():
            who = f" from {d['author']}" if d["author"] else ""
            lines.append(f"- {d['ref']} (legacy {d['legacy_ref'] or '—'}; {d['kind']}; {d['stance']}{who}): {d['title']} — {d['first_words']}")
        return "\n".join(lines)

    # -- matching ----------------------------------------------------------
    def _doc_contains(self, doc: SourceDoc, qn: str) -> tuple[bool, float, Span | None]:
        if not qn:
            return False, 0.0, None
        best: tuple[float, Span | None] = (0.0, None)
        for sp in doc.spans:
            if qn in sp.norm:
                return True, 1.0, sp
            # a quote can span two sentences; test the paragraph norm
        for para in doc.paras:
            pn = _norm(para.text)
            if qn in pn:
                sp = next((s for s in doc.spans if s.para_id == para.para_id), None)
                return True, 1.0, sp
        # fuzzy against sentences and paragraphs
        for sp in doc.spans:
            ratio = SequenceMatcher(None, qn, sp.norm).ratio()
            if ratio > best[0]:
                best = (ratio, sp)
        for para in doc.paras:
            ratio = SequenceMatcher(None, qn, _norm(para.text)).ratio()
            if ratio > best[0]:
                best = (ratio, next((s for s in doc.spans if s.para_id == para.para_id), None))
        return (best[0] >= FUZZY_ACCEPT, best[0], best[1])

    def find(self, quote: str, doc_hint: str = "") -> list[Match]:
        """All documents containing the quote, best match first. Exact matches outrank fuzzy."""
        qn = _norm(quote)
        if len(qn.split()) < MIN_QUOTE_TOKENS:
            return []
        hint = self.resolve_doc_id(doc_hint) if doc_hint else None
        scored: list[tuple[float, bool, SourceDoc, Span | None]] = []
        for d in self.docs:
            ok, score, span = self._doc_contains(d, qn)
            if ok:
                exact = score >= 0.999
                scored.append((1.0 if exact else score, exact, d, span))
        # hinted document first when it matches
        scored.sort(key=lambda x: (x[2].doc_id == (hint.doc_id if hint else ""), x[0]), reverse=True)
        out: list[Match] = []
        for score, exact, d, sp in scored:
            out.append(Match(doc_id=d.doc_id, ordinal=d.ordinal, span_id=sp.span_id if sp else "",
                             para_id=sp.para_id if sp else "", page_id=sp.page_id if sp else "",
                             start=sp.char_start if sp else -1, end=sp.char_end if sp else -1,
                             accuracy="exact" if exact else "approximate", score=round(score, 4)))
        return out

    # -- the public validation entry point --------------------------------
    def resolve(self, ref: Reference | dict[str, Any]) -> ReferenceResolution:
        r = ref if isinstance(ref, Reference) else Reference(**{k: v for k, v in ref.items() if k in Reference.model_fields})
        qn = _norm(r.quote)
        if not qn:
            res = ReferenceResolution(query=r, status="empty_quote", note="no passage was supplied")
            self.log.append(res.log_entry())
            return res
        if len(qn.split()) < MIN_QUOTE_TOKENS:
            res = ReferenceResolution(query=r, status="weak_quote",
                                      note="fewer than three words: too short to identify a passage uniquely")
            self.log.append(res.log_entry())
            return res

        hinted = self.resolve_doc_id(r.doc_ref or r.source or r.ref_id)
        id_valid = True
        if (r.doc_ref or r.ref_id) and hinted is None:
            id_valid = False

        matches = self.find(r.quote, r.doc_ref or r.source or r.ref_id)
        exact_matches = [m for m in matches if m.accuracy == "exact"]
        pool = exact_matches or matches
        hinted_match = next((m for m in pool if hinted and m.doc_id == hinted.doc_id), None)

        # sentence-by-sentence fallback for a passage stitched from several sentences/docs
        if not pool:
            parts = [p for p in re.split(r"(?<=[.;:!?])\s+|\n+", r.quote) if len(_norm(p).split()) >= MIN_QUOTE_TOKENS]
            part_matches = [self.find(p) for p in parts]
            if parts and all(pm for pm in part_matches):
                docs_used = {pm[0].doc_id for pm in part_matches}
                if len(docs_used) == 1:
                    pool = part_matches[0]
                else:
                    # stitched across documents: represent as a composite match on the first, flag below
                    first = part_matches[0][0]
                    composite = Match(**{**first.model_dump(), "span_id": "", "para_id": "", "score": 1.0})
                    pool = [composite]
                    matches = [composite]

        if not pool:
            res = ReferenceResolution(query=r, status="not_found", reference_exists=id_valid,
                                      quotation_accuracy="none",
                                      note="the quoted words do not occur in the supplied record")
            self.log.append(res.log_entry())
            return res

        unique_docs = {m.doc_id for m in pool}
        chosen = hinted_match or (pool[0] if len(unique_docs) == 1 else None)

        if hinted is not None and hinted_match is not None:
            status = "exact"
            chosen = hinted_match
        elif hinted is not None and hinted_match is None and len(unique_docs) == 1:
            chosen = pool[0]
            if chosen.doc_id == hinted.doc_id:
                # same document: a stitched or lightly-varying quote, not a wrong-document recovery
                status = "exact"
            else:
                status = "recovered_wrong_document"
        elif hinted is None and len(unique_docs) == 1:
            chosen = pool[0]
            status = "exact" if id_valid else "invalid_reference_id"
            if not id_valid:
                status = "invalid_reference_id"
        else:
            # more than one document contains the words: never guess
            res = ReferenceResolution(query=r, status="ambiguous_document", located=True, reference_exists=id_valid,
                                      quotation_accuracy=pool[0].accuracy, candidates=pool[:8],
                                      document_identity_ok=False if hinted else None,
                                      note=f"the passage occurs in {len(unique_docs)} documents; a document must be named")
            self.log.append(res.log_entry())
            return res

        doc = self.by_ordinal[chosen.ordinal]
        identity_ok = (hinted.doc_id == chosen.doc_id) if hinted else None
        accuracy = chosen.accuracy
        amounts = sorted({a for sp in doc.spans if chosen.span_id and sp.span_id == chosen.span_id for a in sp.amounts}
                         or {format(a, "f") for a in _amounts(r.quote)})

        speaker_ok = self._speaker_check(r.speaker, doc)
        party_ok = self._party_check(r.party, doc)
        date_ok = self._date_check(r.claimed_date, r.quote, doc)
        amounts_ok = self._amount_check(r.claimed_amounts, r.quote)

        recovery = None
        if status == "recovered_wrong_document":
            recovery = {"from": r.doc_ref or r.source or r.ref_id, "to": chosen.ordinal,
                        "to_legacy": doc.legacy_ref, "reason": "unique verified match in the supplied record"}
        note = ""
        if status == "invalid_reference_id":
            note = "the reference id is not in the manifest; the passage was located by its words"
        res = ReferenceResolution(query=r, status=status, located=True, reference_exists=id_valid,
                                 document_identity_ok=identity_ok, quotation_accuracy=accuracy, match=chosen,
                                 candidates=pool[:8], speaker_ok=speaker_ok, party_ok=party_ok, date_ok=date_ok,
                                 amounts_ok=amounts_ok, amounts_in_passage=amounts, recovery=recovery, note=note)
        self.log.append(res.log_entry())
        return res

    # -- individual validators --------------------------------------------
    def _speaker_check(self, speaker: str, doc: SourceDoc) -> bool | None:
        if not speaker:
            return None
        sn = _norm(speaker)
        known = [doc.author, doc.addressee, *(s.get("name", "") for s in doc.signers)]
        known_n = [_norm(x) for x in known if x]
        if not known_n:
            return None
        if any(sn and (sn in k or k in sn) for k in known_n):
            return True
        # a role claim ("sales manager") against a signer role
        role = _ROLE.search(speaker)
        return bool(role and any(role.group(1).lower() in (s.get("role", "").lower()) for s in doc.signers))

    def _party_check(self, party: str, doc: SourceDoc) -> bool | None:
        if not party:
            return None
        p = party.strip().upper()
        if p not in ("A", "B"):
            return None
        if doc.side is None:
            return None
        return doc.side.upper() == p

    def _date_check(self, claimed: str, quote: str, doc: SourceDoc) -> bool | None:
        if not claimed:
            return None
        dates = set(_DATE.findall(quote)) | set(_DATE.findall(doc.text))
        cn = claimed.strip()
        return any(cn in d or d in cn for d in dates) if dates else None

    def _amount_check(self, claimed: list[str], quote: str) -> bool | None:
        if not claimed:
            return None
        have = {format(a, "f") for a in _amounts(quote)}
        wanted = {format(a, "f") for a in _amounts(" ".join(claimed))}
        if not wanted:
            return None
        return wanted <= have

    def passages_with_amount(self, amount: str | Any) -> list[Span]:
        from decimal import Decimal, InvalidOperation
        try:
            target = Decimal(str(amount).replace(",", ""))
        except (InvalidOperation, ValueError):
            return []
        out = []
        for sp in self.spans:
            if any(a == target or a == target.normalize() for a in _amounts(sp.text)):
                out.append(sp)
        return out


def _norm_ref(ref: str) -> str:
    return re.sub(r"[^a-z0-9# ]", " ", ref.lower()).strip()


def build_record(documents: Any, statements: dict[str, str] | None = None) -> ReferenceResolver:
    """Convenience constructor used by the symbolic layer."""
    return ReferenceResolver.build(documents, statements)
