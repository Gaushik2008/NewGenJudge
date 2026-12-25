"""Section-level amendment events, read from the footnotes India Code prints under a section
("Subs. by Act 18 of 2018, s. 3, for section 10 (w.e.f. 1-10-2018).").

What this gives: for each section, which amending Act changed it, how, and from what date.
What it cannot give: the wording that stood before an amendment. India Code publishes only the
current consolidated text, so for a date before an amendment took effect the honest answer is
"the text in the corpus is the later text; the earlier wording is not available here".
"""
import re
from datetime import date

from ngj.legal_engine.loader import parse_plain_date
from ngj.legal_engine.text import html_to_text

ACTIONS = {"subs": "substituted", "ins": "inserted", "omitted": "omitted", "rep": "repealed", "added": "added",
           "renumbered": "renumbered", "the words": "words changed", "the word": "words changed"}
_NOTE = re.compile(
    r"(?P<action>Subs\.|Ins\.|Omitted|Rep\.|Added|Renumbered|The words?)[^.;]{0,160}?\bby\s+(?:the\s+)?"
    r"(?P<by>Act\s+\d+\s+of\s+\d{4}|s\.\s*\d+[A-Z]?(?:\s+and\s+(?:the\s+)?\w+\s+Sch(?:edule|\.))?,?\s*ibid\.?|Notification\s+No\.\s*[A-Z. ]*\d+\s*\([A-Z]\)|[A-Z][A-Za-z ()]+?(?:Act|Order|Ordinance),?\s+\d{4}(?:\s*\(\d+\s+of\s+\d{4}\))?|A\.\s?O\.\s?\d{4})"
    , re.IGNORECASE)
_WEF = re.compile(r"w\.?\s?e\.?\s?f\.?\s*(\d{1,2}[-./]\d{1,2}[-./]\d{4})", re.IGNORECASE)


def parse_footnotes(html_values: list[str]) -> list[dict]:
    events = []
    for raw in html_values:
        for line in re.split(r"\n|(?<=\))\.\s+(?=\d{1,2}\.\s)", html_to_text(raw)):
            m = _NOTE.search(line)
            if not m:
                continue
            w = _WEF.search(line)
            wef = w.group(1).replace(".", "-").replace("/", "-") if w else ""
            effective = parse_plain_date(wef) if wef else None
            events.append({"action": ACTIONS[m.group("action").lower().rstrip(".")], "by": re.sub(r"\s+", " ", m.group("by")),
                           "effective_date": effective.isoformat() if effective else None,
                           "effective_source_text": w.group(1) if w else None, "note": re.sub(r"\s+", " ", line).strip()[:400]})
    return events


def as_of(amendments: list[dict], on: date) -> dict:
    """Is the corpus text of a section the text that applied on `on`?"""
    if not amendments:
        return {"status": "no_amendments_recorded", "requires_review": False,
                "explanation": "India Code prints no amendment footnote for this section, so its text is taken as unchanged "
                               "since enactment. Footnotes can be incomplete; check if the point is critical."}
    undated = [a for a in amendments if a["effective_date"] is None]
    later = [a for a in amendments if a["effective_date"] and date.fromisoformat(a["effective_date"]) > on]
    if later:
        return {"status": "later_amended_text_only", "requires_review": True, "amendments_after_that_date": later,
                "explanation": f"The text in the corpus includes changes that took effect after {on.isoformat()} "
                               f"({'; '.join(a['by'] + ' from ' + a['effective_date'] for a in later)}). The wording in force on "
                               "that date is not in the corpus and must be obtained before relying on this section."}
    if undated:
        return {"status": "amendment_dates_unknown", "requires_review": True, "amendments_without_date": undated,
                "explanation": "This section has been amended but the footnote gives no effective date for at least one change, "
                               "so whether the corpus text applied on that date cannot be decided here."}
    return {"status": "text_applicable", "requires_review": False,
            "explanation": f"Every recorded amendment to this section took effect on or before {on.isoformat()}, so the corpus "
                           "text is the text as amended at that date."}
