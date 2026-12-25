"""Does the cited material actually back the claim? Reference *existence* is checked in
validate.py; this module checks *support*, by rules that can be explained to a reader:

- quoted words must appear in a cited document (else: misquotation);
- a quotation cut off just before a qualifying word in the source is flagged (selective quotation);
- rupee amounts in the claim must appear in a cited document (else: unsupported figure);
- the claim must share enough distinctive words with what it cites (else: the citation does not
  appear to address the claim);
- relying on a document the other side disputes, or on one that the other side's cited
  document contradicts on a figure, is flagged;
- a cited judgment page must share distinctive words with the point (else the page pin is dropped).

These are lexical tests. They catch citations that plainly do not fit; they cannot confirm that
a citation is legally sufficient. The level reported is therefore `lexical_support`, not truth.
"""
import re
from decimal import Decimal, InvalidOperation

from ngj.legal_engine.search import tokens
from ngj.temporal_engine.engine import known_dates, parse_dates

# Double and curly quotes only: a straight apostrophe is far more often a possessive than a quotation mark.
_QUOTE = re.compile(r"[\"“]([^\"“”]{12,300})[\"”]")
_AMOUNT = re.compile(r"(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)", re.IGNORECASE)
_QUALIFIERS = re.compile(r"^\W*(?:\w+\W+){0,4}?(not|unless|except|provided|only|if|subject to|but|however|save|until|once|less|so long as|as long as)\b", re.IGNORECASE)
_GENERIC = frozenset(["party", "parties", "contract", "agreement", "claim", "claims", "evidence", "document", "documents", "amount", "payment", "paid", "pay", "entitled", "case", "issue", "under", "law", "legal", "act", "section", "court"])


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\s+", " ", text.lower())).strip()


def _amounts(text: str) -> set[Decimal]:
    out = set()
    for m in _AMOUNT.finditer(text):
        try:
            out.add(Decimal(m.group(1).replace(",", "")).normalize())
        except InvalidOperation:
            continue
    return out


_WORDNUM = {w: i for i, w in enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"])}
_COUNT = re.compile(r"\b(\d{1,3}|" + "|".join(_WORDNUM) + r")\s+(?:monthly\s+|equal\s+|more\s+|further\s+)?"
                    r"(instalments?|installments?|months?|days?|weeks?|years?|payments?|cartons?|units?|items?|times)\b", re.IGNORECASE)


def derivable(cited_texts: list[str], said: str = "") -> set[Decimal]:
    """Figures that follow from the cited documents by plain arithmetic: any figure in them; a sum
    or difference of two; a figure times a count that is actually stated ("ten instalments",
    "for 20 days") or times the number of times it appears (three credits of Rs 20,000); and one
    figure less such a product (a loan less the instalments paid). A multiple with no stated
    count is not derivable: Rs 12,500 a day does not make Rs 25,000 a day."""
    occurrences: dict[Decimal, int] = {}
    for text in cited_texts:
        for m in _AMOUNT.finditer(text):
            try:
                v = Decimal(m.group(1).replace(",", "")).normalize()
            except InvalidOperation:
                continue
            occurrences[v] = occurrences.get(v, 0) + 1
    counts = set()
    for m in _COUNT.finditer(" ".join(cited_texts) + " " + said):
        n = _WORDNUM.get(m.group(1).lower()) if not m.group(1).isdigit() else int(m.group(1))
        if n and 2 <= n <= 366:
            counts.add(n)
    base = list(occurrences)[:40]
    out = set(base)
    products = set()
    for a in base:
        for k in counts | set(range(2, occurrences[a] + 1)):
            products.add((a * k).normalize())
    out |= products
    for a in base:
        for b in base:
            if a == b and occurrences[a] < 2:
                continue  # a figure that appears once cannot be added to itself
            out.add((a + b).normalize())
            out.add(abs(a - b).normalize())
        for m in products:
            out.add(abs(a - m).normalize())
            out.add((a + m).normalize())
    return out


def distinctive(text: str) -> set[str]:
    return {t for t in tokens(text) if len(t) > 3 and t not in _GENERIC and not t.isdigit()}


_NEG = re.compile(r"\b(not|no|never|neither|nor|none|cannot|without|refus\w+|fail\w+|den(y|ied|ies)|reject\w+|n't|outside|exclud\w+|excus\w+|exempt\w*|reliev\w+)\b", re.IGNORECASE)
_COND = re.compile(r"\b(if|provided|unless|only after|only if|subject to|on condition|conditional|less (unpaid|the)|until|once)\b", re.IGNORECASE)
_HEDGE = re.compile(r"\b(may|might|possibl[ey]|about|approximately|around|perhaps|tentativ\w+|discuss\w+|propos\w+|could)\b", re.IGNORECASE)
_CATEGORICAL = re.compile(r"\b(agreed|promised|confirmed|undertook|guaranteed|committed|will|would deliver|settled)\b", re.IGNORECASE)
_TOTAL = re.compile(r"\b(in full|fully|entire|whole|all \d+|all the|full price|complete(ly)? (paid|repaid|delivered))\b", re.IGNORECASE)
_PARTIAL = re.compile(r"\b(advance|part(ial|ly)?|balance|outstanding|instalments? (have|has) been received|\d+ of the \d+|remaining|"
                      r"three instalments|some of|due date)\b", re.IGNORECASE)
_INFER = re.compile(r"\b(must have|must be|clearly (intends?|shows?|means?)|proves? that|it follows|necessarily|obviously|"
                    r"can only mean|therefore .* (waived|admitted|accepted|intended))\b", re.IGNORECASE)


_SENTENCE = re.compile(r"(?<!\bRs\.)(?<!\bNo\.)(?<!\bCl\.)(?<=[.!?;])\s+|\n+")   # "Rs. 12,500" is not a sentence end
_FUNCTION = frozenset(["from", "more", "than", "unless", "with", "have", "been", "will", "were", "this", "that", "they", "their", "there",
                       "would", "after", "before", "only", "into", "each", "when", "also", "said", "says", "wrote", "shows", "records"])
_NUMBER_OF = re.compile(r"\b(\d{1,6})(?:\s+of\s+the\s+(\d{1,6}))?\s+([a-z]{4,})\b", re.IGNORECASE)
_NOT_COUNTED = re.compile(r"^(days?$|weeks?$|months?$|years?$|hours?$|jan|feb|mar|apr|may|june?|july?|aug|sep|oct|nov|dec|more|less|than|percent|rupee)", re.IGNORECASE)


def _content(text: str) -> set[str]:
    return distinctive(text) - _FUNCTION


def _counts(text: str) -> dict[str, set[int]]:
    """"480 cartons", "200 bales": the numbers stated for each counted thing."""
    out: dict[str, set[int]] = {}
    for n, of, noun in _NUMBER_OF.findall(text):
        if not _NOT_COUNTED.match(noun):
            out.setdefault(noun.lower().rstrip("s"), set()).update(int(x) for x in (n, of) if x)
    return out


def _negative(sentence: str, words: set[str]) -> bool:
    """A negative counts only in the clause that is about the claim: in "refund the deposit within
    15 days, failing which proceedings will be filed", nothing negative is said about the deposit."""
    return any(_NEG.search(c) and words & _content(c) for c in re.split(r"[,;:]|\bwhich\b|\bbut\b", sentence))


def _best_sentence(claim: str, texts: list[str]) -> tuple[str, float]:
    """The sentence in the cited documents closest to the claim, and the share of the claim's
    distinctive words it contains."""
    words = distinctive(claim)
    best, score = "", 0.0
    for text in texts:
        for sent in _SENTENCE.split(text):
            share = len(words & distinctive(sent)) / len(words) if words else 0.0
            if share > score:
                best, score = sent, share
    return best, score


def _propositional(claim: str, texts: dict[int, str]) -> list[tuple[str, str]]:
    """Checks on what the document says versus what the claim says it says. Each needs the claim
    and one sentence of the document to be about the same thing (40% of the claim's words)."""
    out = []
    sent = _best_sentence(claim, list(texts.values()))[0]
    bare = _QUOTE.sub(" ", claim)  # a quotation is judged by the quotation checks, not these
    quoted = bool(_QUOTE.search(claim))
    words = _content(claim)
    sentences = [x for t in texts.values() for x in _SENTENCE.split(t)]
    close = [x for x in sentences if words and len(words & _content(x)) / len(words) >= 0.4]
    # A claim that states a figure is about the sentence that carries that figure, whatever else shares its words.
    with_figure = [x for x in sentences if _amounts(bare) & _amounts(x)]
    if with_figure:   # and if that sentence is not otherwise close to the claim, no sentence is compared with it
        close = [x for x in close if x in with_figure]
    if close:
        if not any(x == sent for x in close):
            sent = max(close, key=lambda x: len(words & _content(x)))
        neg_c = bool(_NEG.search(claim))  # the whole claim, quotation included
        # A negative claim needs some matching sentence that is negative. A positive claim must not rest on a negative
        # sentence: its closest one, or another close one that carries a word of the claim the closest one lacks
        # ("An extension was agreed" against "... discussed a possible extension ... No extension was agreed.").
        rest = words - _content(sent)
        mismatch = (not any(_NEG.search(x) for x in close)) if neg_c else \
            _negative(sent, words) or any(_negative(x, words) and rest & _content(x) for x in close)
        condition = _COND.search(sent)
        if mismatch:
            out.append(("negation_mismatch", "The document's sentence and the claim differ on a negative: one says it did not or is not, the other that it did or is."))
        # Omitted only if the claim says nothing of what the condition is about.
        if condition and not _COND.search(claim) and not mismatch and not quoted and not words & _content(sent[condition.end():]):
            out.append(("condition_omitted", "The document states this subject to a condition that the claim leaves out."))
        if _HEDGE.search(sent) and _CATEGORICAL.search(bare) and not _HEDGE.search(bare) and not neg_c:
            out.append(("ambiguity_ignored", "The document is tentative on this point; the claim states it as settled."))
    all_text = " ".join(texts.values())
    claim_dates = {m.value for m in parse_dates(bare) if m.value}
    if claim_dates and not claim_dates <= known_dates(list(texts.values())):
        out.append(("date_mismatch", "The claim gives a date that is not in the cited document."))
    # An inference about what someone intends is flagged as an inference below, not as an overstated payment.
    if _TOTAL.search(bare) and _PARTIAL.search(all_text) and not _TOTAL.search(all_text) and not _INFER.search(bare):
        out.append(("overstated_payment", "The claim says all or in full; the document records only part."))
    if _INFER.search(bare):
        out.append(("unsupported_inference", "The claim draws a conclusion about intention, fault or waiver that the document does not state."))
    return out


def assess(claim: str, reasoning: str, cited: dict[int, dict], opposing: dict[int, dict] | None = None) -> dict:
    """cited / opposing: {evidence_id: {"text": ..., "stance": ...}}. Returns the support record
    stored with the argument: level, overlap and a list of plain-language flags."""
    flags: list[str] = []
    said = f"{claim} {reasoning}"
    texts = {i: e["text"] for i, e in cited.items()}
    joined = _norm(" ".join(texts.values()))
    if not cited:
        return {"level": "no_evidence_cited", "overlap": 0.0, "flags": [], "kinds": [], "classification": "insufficient_evidence"}
    kinds = []
    for quote in _QUOTE.findall(said):
        q = _norm(quote)
        if len(q.split()) < 3:
            continue
        if q not in joined:
            flags.append(f"Quotes words that are not in any cited document: “{quote[:80]}”.")
            kinds.append("misquotation")
            continue
        for text in texts.values():
            pos = _norm(text).find(q)
            if pos >= 0 and _QUALIFIERS.match(_norm(text)[pos + len(q): pos + len(q) + 60]):
                flags.append(f"Quotation stops just before a qualifying word in the source: “{quote[:60]}…”.")
                kinds.append("selective_quotation")
                break
    cited_amounts = set().union(*(_amounts(t) for t in texts.values())) if texts else set()
    missing = sorted(_amounts(said) - derivable(list(texts.values()), said))
    if missing:
        flags.append("States an amount that is not in any cited document: " + ", ".join(f"Rs {a:f}" for a in missing) + ".")
        kinds.append("unsupported_figure")
    # Counted things ("220 bales") are checked like money: the number must be stated for that thing, or be the
    # sum or difference of two that are.
    stated = _counts(" ".join(texts.values()))
    for noun, numbers in _counts(_QUOTE.sub(" ", claim)).items():
        have = stated.get(noun, set())
        reachable = have | {a + b for a in have for b in have if a != b} | {abs(a - b) for a in have for b in have}
        if have and not numbers <= reachable:
            flags.append(f"States a number of {noun}s that the cited document does not: {', '.join(str(n) for n in sorted(numbers - reachable))}.")
            kinds.append("unsupported_figure")
            missing = missing or [Decimal(0)]
    claim_words = distinctive(claim)
    shared = len(claim_words & distinctive(" ".join(texts.values())))
    overlap = shared / len(claim_words) if claim_words else 0.0
    disputed = sorted(i for i, e in cited.items() if e.get("stance") == "disputed")
    if disputed:
        flags.append(f"Relies on evidence the other side disputes: {', '.join(f'#{i}' for i in disputed)}.")
        kinds.append("disputed_evidence")
    if opposing:
        against = set().union(*(_amounts(e["text"]) for e in opposing.values()))
        clash = sorted((_amounts(claim) & cited_amounts) - against) if against and _amounts(claim) else []
        if clash and against:
            flags.append("The figure relied on differs from the figures in the opposing document(s) cited against it.")
            kinds.append("contradictory_evidence")
    for kind, flag in _propositional(claim, texts):
        kinds.append(kind)
        flags.append(flag)
    if overlap < 0.2 and shared < 3:  # long reasoning dilutes the ratio; three shared distinctive words is the floor
        flags.append("The cited document(s) share almost no distinctive words with the claim; they do not appear to address it.")
        kinds.append("citation_does_not_address_claim")
        level = "not_shown"
    elif (overlap < 0.45 and shared < 6) or kinds:
        level = "partial"
    else:
        level = "lexical_support"
    # A figure or date the document does not have is "not shown"; if the sentence the claim is about gives a different
    # one, the document contradicts the claim.
    passage, share = _best_sentence(claim, list(texts.values()))
    differs = share >= 0.4 and (("unsupported_figure" in kinds and (_amounts(passage) or _counts(passage))) or
                                ("date_mismatch" in kinds and parse_dates(passage)))
    return {"level": level, "overlap": round(overlap, 2), "flags": flags, "kinds": kinds,
            "classification": "contradicted" if differs else classify(kinds, level),
            # what was checked, so a reader can follow the assessment
            "checked": {"passage": passage[:300], "passage_share": round(share, 2),
                        "amounts": sorted(f"{a:f}" for a in _amounts(said)), "dates": sorted(str(m.value) for m in parse_dates(claim) if m.value)}}


_CLASS = {"negation_mismatch": "contradicted",
          "citation_does_not_address_claim": "insufficient_evidence", "unsupported_inference": "insufficient_evidence",
          "unsupported_figure": "insufficient_evidence", "date_mismatch": "insufficient_evidence", "misquotation": "insufficient_evidence",
          "contradictory_evidence": "requires_human_review", "disputed_evidence": "requires_human_review",
          "ambiguity_ignored": "ambiguous",
          "condition_omitted": "partially_supported", "selective_quotation": "partially_supported", "overstated_payment": "partially_supported"}
_ORDER = ["contradicted", "insufficient_evidence", "requires_human_review", "ambiguous", "partially_supported"]


def classify(kinds: list[str], level: str) -> str:
    """One of six classes, the most serious problem found deciding. "Directly supported" needs
    every check to pass and strong word overlap with the cited text; weak overlap with nothing
    else wrong is not acceptance, it goes to a person."""
    if level == "no_evidence_cited":
        return "insufficient_evidence"
    found = {_CLASS[k] for k in kinds}
    for c in _ORDER:
        if c in found:
            return c
    return "directly_supported" if level == "lexical_support" else "requires_human_review"


def page_addresses_point(point_text: str, page_text: str) -> bool:
    words = distinctive(point_text)
    return bool(words) and len(words & distinctive(page_text)) / len(words) >= 0.15
