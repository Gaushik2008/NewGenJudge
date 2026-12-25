"""Structure read out of a judgment's text by fixed rules: numbered paragraphs, exact-quote
locations, and what the official reporter's headnote says (facts summary, holdings, how earlier
cases were treated). Nothing here is produced by a model, and nothing is invented: a judgment
with no recognisable paragraph numbering simply has none, and is cited by page and text span.
"""
import re
from dataclasses import dataclass

# "12. The ..." and sub-paragraphs "3.6. The ..." / "3.8    The ..." as printed. A bare number needs its full stop
# ("1 SCC 243" is a citation, not paragraph 1); dates such as 23.10.2018 never match.
_PARA_START = re.compile(r"(?m)^[ \t]*(\d{1,3})(?:\.(\d{1,2})\.?|\.)[ \t]+(?=[A-Z\"“(\[])")
_JURISDICTION = re.compile(r"(CIVIL|CRIMINAL|ORIGINAL|EXTRAORDINARY|INHERENT|ADVISORY)?\s*(APPELLATE|ORIGINAL|CIVIL)\s+JURISDICTION", re.IGNORECASE)
_HELD = re.compile(r"\b(HELD|Held)\s*:")
TREATMENTS = {
    "relied on": "relied_on", "relied upon": "relied_on", "followed": "followed", "applied": "applied", "approved": "approved",
    "affirmed": "affirmed", "explained": "explained", "distinguished": "distinguished", "held inapplicable": "distinguished",
    "inapplicable": "distinguished", "referred to": "referred_to", "referred": "referred_to", "cited": "referred_to",
    "overruled": "overruled", "disapproved": "disapproved", "doubted": "doubted", "reversed": "reversed",
    "not followed": "not_followed", "limited": "limited", "held per incuriam": "per_incuriam", "considered": "considered",
}
_T = "|".join(sorted(map(re.escape, TREATMENTS), key=len, reverse=True))
# "<case name> [1964] 1 SCR 515, relied on."  /  "<case name> (2015) 4 SCC 136 – referred to."
_TREATMENT_LINE = re.compile(
    rf"(?P<case>[A-Z][^;\n]{{6,220}}?(?:\[\d{{4}}\]|\(\d{{4}}\)|A\.?\s?I\.?\s?R\.?\s?\d{{4}}|\d{{4}}\s+(?:SCC|SCR|INSC))[^;\n]{{0,90}}?)"
    rf"\s*[,;:–—-]+\s*(?P<t>{_T})\b", re.IGNORECASE)


@dataclass
class Para:
    number: str | None
    ordinal: int
    page: int
    start: int   # character offset in that page's text
    text: str


def paragraphs(pages: list[tuple[int, str]]) -> list[Para]:
    """Numbered paragraphs exactly as printed (including sub-paragraphs such as 3.6). The longest
    run that starts at 1 and only ever steps to the next number or sub-number is taken as the
    judgment's numbering; fewer than five in a row means 'not numbered'."""
    marks = []
    for pi, (_, text) in enumerate(pages):
        # paragraph 1 often follows the judge's name on the same line: "INDU MALHOTRA, J. 1. The present ..."
        for m in re.finditer(r"\bJ{1,2}\.\s+(1)\.[ \t]+(?=[A-Z])", text):
            marks.append((1, 0, "1", pi, m.start(1)))
        for m in _PARA_START.finditer(text):
            label = m.group(1) + (f".{m.group(2)}" if m.group(2) else "")
            marks.append((int(m.group(1)), int(m.group(2)) if m.group(2) else 0, label, pi, m.start()))
    # The reporter's headnote has its own numbering ("Held: 1. ... 2. ..."). The judgment's paragraphs
    # start after the line naming the jurisdiction ("CIVIL APPELLATE JURISDICTION: Civil Appeal No. ...").
    for pi, (_, text) in enumerate(pages[:12]):
        cut = _JURISDICTION.search(text)
        if cut:
            marks = [m for m in marks if (m[3], m[4]) > (pi, cut.start())]
            break
    marks.sort(key=lambda m: (m[3], m[4]))
    best: list[tuple] = []
    for i, first in enumerate(marks):
        if first[0] != 1 or first[1] > 1:
            continue
        chain = [first]
        for cand in marks[i + 1:]:
            major, minor = chain[-1][0], chain[-1][1]
            same_major = cand[0] == major and cand[1] > minor and cand[1] - minor <= 2
            next_major = cand[0] == major + 1 and cand[1] <= 1
            if same_major or next_major:
                chain.append(cand)
        if len(chain) > len(best):
            best = chain
        if len(best) > 400:
            break
    if len(best) < 5:
        return []
    out = []
    for k, (_, _, label, pi, pos) in enumerate(best):
        end_pi, end_pos = (best[k + 1][3], best[k + 1][4]) if k + 1 < len(best) else (len(pages) - 1, len(pages[-1][1]))
        if end_pi == pi:
            text = pages[pi][1][pos:end_pos]
        else:
            text = pages[pi][1][pos:] + "".join("\n" + pages[j][1] for j in range(pi + 1, end_pi)) + "\n" + pages[end_pi][1][:end_pos]
        out.append(Para(label, k, pages[pi][0], pos, text.strip()[:12000]))
    return out


_SUBMISSION = re.compile(r"\b(learned (senior |additional )?(counsel|advocate|solicitor)|it (was|is|has been) (submitted|contended|urged|argued)|"
                         r"(submitted|contended|urged|argued|submits|contends) that|on behalf of the (appellant|respondent|petitioner|plaintiff|defendant)s?|"
                         r"according to the (appellant|respondent|petitioner|plaintiff|defendant)s?)\b", re.IGNORECASE)
_FINDING = re.compile(r"\b(we (hold|are of the (view|opinion)|find|conclude|have no hesitation|are unable to (accept|agree))|in our (view|opinion|considered)|"
                      r"we,? therefore|it is (hereby )?held|we see no (merit|reason|force)|the appeals? (is|are|stands?) (allowed|dismissed))\b", re.IGNORECASE)
_SEPARATE = re.compile(r"\b(dissenting|I (respectfully )?(disagree|differ|dissent)|I am unable to agree|minority (view|opinion|judgment))\b")


def passage_role(text: str) -> str:
    """What a paragraph is doing, by cue phrases only: reporting what a party argued, stating
    what the Court found, or speaking in the first person singular against the others. Most
    paragraphs carry no cue and stay "unclassified"; nothing here says what the ratio is."""
    if _SEPARATE.search(text):
        return "separate_or_dissenting_opinion"
    submission, finding = bool(_SUBMISSION.search(text)), bool(_FINDING.search(text))
    return "party_submission" if submission and not finding else "judicial_finding" if finding and not submission else "unclassified"


def norm(text: str) -> str:
    text = text.lower().replace("­", "")
    text = re.sub(r"(?<=[a-z])[-·•]\s+(?=[a-z])", "", text)  # words split across lines by the printer or the scan
    text = re.sub(r"[‘’`´]", "'", re.sub(r"[“”]", '"', text))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9'\" ]+", " ", text)).strip()


def find_quote(quote: str, pages: list[tuple[int, str]], paras: list[Para]) -> dict | None:
    """Where a quotation sits: page, paragraph number if the judgment is numbered, and how it
    matched. 'exact' means the same words in the same order after whitespace and line-break
    hyphens are normalised; 'near' means at least 92% of the words in order (scanned reports
    carry OCR errors). None when the words are not in the judgment."""
    import difflib
    q = norm(quote)
    words = q.split()
    if len(words) < 4:
        return None

    def located(page: int | None, how: str, ratio: float) -> dict:
        para = next((p for p in paras if q in norm(p.text)), None) or \
            next((p for p in paras if p.page == page and difflib.SequenceMatcher(None, words, norm(p.text).split(), autojunk=False)
                  .find_longest_match().size >= max(4, len(words) // 3)), None)
        return {"page": page if page is not None else (para.page if para else None),
                "paragraph": para.number if para else None, "match": how, "similarity": round(ratio, 3)}

    for page, text in pages:
        if q in norm(text):
            return located(page, "exact", 1.0)
    if q in norm(" ".join(t for _, t in pages)):
        return located(None, "exact", 1.0)  # runs across a page break
    best = (0.0, None)
    for page, text in pages:
        tokens = norm(text).split()
        m = difflib.SequenceMatcher(None, words, tokens, autojunk=False)
        anchor = m.find_longest_match()  # the longest run of identical words fixes where the quotation would sit
        if anchor.size < 3:
            continue
        lo = max(0, anchor.b - anchor.a)
        window = tokens[lo: lo + len(words) + 2]
        # share of the quotation's words found, in order, at that place
        ratio = sum(b.size for b in difflib.SequenceMatcher(None, words, window, autojunk=False).get_matching_blocks()) / len(words)
        if ratio > best[0]:
            best = (ratio, page)
    return located(best[1], "near", best[0]) if best[0] >= 0.92 else None


def headnote(pages: list[tuple[int, str]]) -> dict:
    """The reporter's headnote from the first pages of an SCR report: the summary before 'HELD',
    the holdings after it, and treatment notes. Empty when the layout is not recognised (for
    example, a court copy with no headnote)."""
    head = "\n".join(t for _, t in pages[:6])
    cut = _JURISDICTION.search(head)
    region = head[: cut.start()] if cut and cut.start() > 400 else head[:9000] if _HELD.search(head[:9000]) else ""
    if not region:
        return {"summary": "", "holdings": [], "treatments": []}
    held = _HELD.search(region)
    summary = re.sub(r"\s+", " ", region[: held.start()] if held else region).strip()
    holdings = []
    if held:
        body = region[held.end():]
        parts = re.split(r"\n\s*(?=\(?(?:\d{1,2}|[ivx]{1,4})[.)]\s)|\n\s*(?=HELD\s*:)", body)
        for part in parts:
            text = re.sub(r"\s+", " ", part).strip()
            if len(text) > 80:
                pages_ref = [int(x) for x in re.findall(r"\[\s*(\d{2,4})\s*[-A-H ,]*\]", text)][:6]
                holdings.append({"text": text[:3000], "report_pages": pages_ref})
    treatments = []
    for m in _TREATMENT_LINE.finditer(region):
        case = re.sub(r"\s+", " ", m.group("case")).strip(" ,;")
        treatments.append({"cited_text": case[-260:], "treatment": TREATMENTS[m.group("t").lower()],
                           "passage": re.sub(r"\s+", " ", region[max(0, m.start() - 20): m.end() + 5]).strip()[:420]})
    return {"summary": summary[:6000], "holdings": holdings[:20], "treatments": treatments[:60]}
