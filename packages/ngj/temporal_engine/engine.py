"""TemporalLegalEngine: every date the system relies on is read, normalised and compared here,
by fixed rules. A model never supplies or alters a date: dates in model output are checked
against the dates actually found in the record, and any that are not there are struck out.

Conventions
- Numeric dates are read day-first (the Indian convention) unless the same document contains a
  date that can only be month-first, in which case the document is month-first.
- A numeric date whose day and month are both 12 or less and differ is *ambiguous* unless the
  document's convention is established by another date in it.
- Two-digit years are never guessed: the mention is reported as ambiguous with no value.
- The original text of every date is kept next to its normalised value.
"""
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
MONTHS |= {m[:3]: i for m, i in list(MONTHS.items())} | {"sept": 9}
_MON = "|".join(sorted(MONTHS, key=len, reverse=True))
_ISO = re.compile(r"(?<![\d/-])(\d{4})-(\d{1,2})-(\d{1,2})(?![\d/-])")
# A trailing full stop is sentence punctuation unless a digit follows it.
_NUM = re.compile(r"(?<![\d/-])(?<!\d\.)(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})(?![\d/-])(?!\.\d)")
_DMY_WORDS = re.compile(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?[\s,-]+(?:of\s+)?({_MON})[a-z]*\.?,?[\s-]+(\d{{4}})(?!\d)", re.IGNORECASE)
_MDY_WORDS = re.compile(rf"\b({_MON})[a-z]*\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})(?!\d)", re.IGNORECASE)
# What a date is doing in the sentence, from the words just before it.
ROLES = [
    ("due", r"\b(due|payable|pay by|payment by|on or before|deadline|last date|not later than)\b"),
    ("execution", r"\b(dated|executed|signed|entered into|made on|agreement of|this \d|made this)\b"),
    ("payment", r"\b(paid|received|credited|transfer(red)?|remitted|advance|deposited)\b"),
    ("delivery", r"\b(deliver(ed|y)|handed over|dispatched|shipped|completed|went live|launched|vacated)\b"),
    ("notice", r"\b(notice|letter|email|message|wrote|informed|complain(t|ed)|demand(ed)?)\b"),
    ("breach", r"\b(breach|default|failed|refus(ed|al)|stopped working|defect|rescind(ed)?|terminat(ed|ion))\b"),
]


@dataclass
class DateMention:
    raw: str                      # exactly as written in the source
    start: int
    value: str | None             # ISO date, or None when it cannot be fixed
    form: str                     # iso | numeric | written
    ambiguous: bool = False
    alternative: str | None = None  # the other reading of an ambiguous numeric date
    problem: str | None = None    # invalid_date | two_digit_year | ambiguous_day_month | conflicting_conventions
    role: str = "unspecified"
    snippet: str = ""

    def dict(self) -> dict:
        return asdict(self)


def _safe(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d) if 1800 <= y <= 2200 else None
    except ValueError:
        return None


def _role(text: str, start: int) -> str:
    before = text[max(0, start - 70): start].lower()
    best, best_pos = "unspecified", -1
    for role, pattern in ROLES:
        for m in re.finditer(pattern, before):
            if m.end() > best_pos:
                best, best_pos = role, m.end()
    return best


def parse_dates(text: str) -> list[DateMention]:
    out: list[DateMention] = []
    taken: list[tuple[int, int]] = []

    def free(m) -> bool:
        return not any(a < m.end() and m.start() < b for a, b in taken)

    def add(m, mention: DateMention) -> None:
        taken.append((m.start(), m.end()))
        mention.role = _role(text, m.start())
        mention.snippet = re.sub(r"\s+", " ", text[max(0, m.start() - 80): m.end() + 80]).strip()
        out.append(mention)

    for m in _ISO.finditer(text):
        d = _safe(int(m[1]), int(m[2]), int(m[3]))
        add(m, DateMention(m[0], m.start(), d.isoformat() if d else None, "iso", problem=None if d else "invalid_date"))
    for pattern, order in ((_DMY_WORDS, "dmy"), (_MDY_WORDS, "mdy")):
        for m in pattern.finditer(text):
            if not free(m):
                continue
            day, mon = (m[1], m[2]) if order == "dmy" else (m[2], m[1])
            d = _safe(int(m[3]), MONTHS[mon.lower()[:4] if mon.lower()[:4] == "sept" else mon.lower()[:3]], int(day))
            add(m, DateMention(m[0], m.start(), d.isoformat() if d else None, "written", problem=None if d else "invalid_date"))
    numeric = [m for m in _NUM.finditer(text) if free(m)]
    # The document's own convention: a date valid only one way round settles the others.
    only_dmy = any(int(m[1]) > 12 >= int(m[3]) for m in numeric if len(m[4]) == 4)
    only_mdy = any(int(m[3]) > 12 >= int(m[1]) for m in numeric if len(m[4]) == 4)
    for m in numeric:
        a, b, year = int(m[1]), int(m[3]), m[4]
        if len(year) == 2:
            add(m, DateMention(m[0], m.start(), None, "numeric", ambiguous=True, problem="two_digit_year"))
            continue
        y = int(year)
        dmy, mdy = _safe(y, b, a), _safe(y, a, b)
        if not dmy and not mdy:
            add(m, DateMention(m[0], m.start(), None, "numeric", problem="invalid_date"))
        elif only_dmy and only_mdy:
            pick = dmy or mdy
            add(m, DateMention(m[0], m.start(), pick.isoformat() if a > 12 or b > 12 else None, "numeric",
                               ambiguous=not (a > 12 or b > 12), problem="conflicting_conventions"))
        elif dmy and not mdy:
            add(m, DateMention(m[0], m.start(), dmy.isoformat(), "numeric"))
        elif mdy and not dmy:
            add(m, DateMention(m[0], m.start(), mdy.isoformat(), "numeric"))
        elif a == b or only_dmy:
            add(m, DateMention(m[0], m.start(), dmy.isoformat(), "numeric"))
        elif only_mdy:
            add(m, DateMention(m[0], m.start(), mdy.isoformat(), "numeric"))
        else:  # both readings valid, nothing in the document settles it: day-first, flagged
            add(m, DateMention(m[0], m.start(), dmy.isoformat(), "numeric", ambiguous=True,
                               alternative=mdy.isoformat(), problem="ambiguous_day_month"))
    return sorted(out, key=lambda x: x.start)


def known_dates(texts: list[str], extra: list[date | str | None] = ()) -> set[str]:
    """Every reading of every date in the record (both readings of an ambiguous one)."""
    known = {d.isoformat() if isinstance(d, date) else d for d in extra if d}
    for text in texts:
        for m in parse_dates(text):
            known |= {v for v in (m.value, m.alternative) if v}
    return known


def scrub_dates(text: str, known: set[str]) -> tuple[str, list[str]]:
    """Strike out any date in model-written `text` that is not in the record.
    Returns the cleaned text and one problem line per date removed."""
    problems, pieces, last = [], [], 0
    for m in parse_dates(text):
        readings = {v for v in (m.value, m.alternative) if v}
        if readings and readings & known:
            continue
        near = ""
        if m.value and known:
            target = date.fromisoformat(m.value)
            closest = min(known, key=lambda k: abs((date.fromisoformat(k) - target).days))
            near = f"; the nearest date in the record is {closest}"
        problems.append(f"stated the date {m.raw!r}, which does not appear in the record{near}")
        pieces += [text[last:m.start], "[date not in the record]"]
        last = m.start + len(m.raw)
    return "".join(pieces) + text[last:], problems


# ---- periods ------------------------------------------------------------------------------------
def add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 February in a non-leap target year
        return d.replace(year=d.year + years, day=28)


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        if (r := _safe(y, m, day)):
            return r
    raise ValueError("unreachable")


def limitation(cause: date, *, years: int = 0, months: int = 0, days: int = 0, today: date) -> dict:
    """The period runs from the day after the cause of action; the last day is the anniversary."""
    if today < cause:
        return {"status": "cause_of_action_in_future", "requires_review": True, "last_day": None}
    last = add_months(add_years(cause, years), months) + timedelta(days=days)
    return {"cause_of_action": cause.isoformat(), "last_day": last.isoformat(),
            "status": "within_time" if today <= last else "out_of_time_unless_delay_condoned",
            "days_remaining": (last - today).days, "requires_review": True}


def precedent_eligible(decided: date, as_of: date) -> bool:
    """A judgment can be relied on in a matter viewed as of `as_of` only if decided before it."""
    return decided < as_of


@dataclass
class Timeline:
    events: list[dict] = field(default_factory=list)
    ambiguous: list[dict] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)
    clarifications: list[str] = field(default_factory=list)

    def dict(self) -> dict:
        return asdict(self)


def timeline(documents: list[dict], dispute_date: date | None = None) -> Timeline:
    """documents: [{id, title, text}]. Orders dated events, lists ambiguous dates, and reports
    contradictions it can see by rule: one role given two different dates across documents,
    payment or delivery before execution, and a stated dispute date found in no document."""
    t = Timeline()
    by_role: dict[str, set[str]] = {}
    for doc in documents:
        for m in parse_dates(doc["text"]):
            entry = {"evidence_id": doc["id"], "title": doc.get("title", ""), "raw": m.raw, "date": m.value,
                     "role": m.role, "snippet": m.snippet, "problem": m.problem}
            if m.problem:
                t.ambiguous.append(entry | {"alternative": m.alternative})
                reading = (f"read as {m.value} (day first); could also be {m.alternative}" if m.alternative
                           else "could not be fixed to a date")
                t.clarifications.append(f"Evidence #{doc['id']}: the date {m.raw!r} is unclear ({m.problem.replace('_', ' ')}): {reading}. Please confirm it.")
            if m.value:
                t.events.append(entry)
                if m.role in ("execution", "due") and not m.ambiguous:
                    by_role.setdefault(f"{m.role}:{doc['id']}", set()).add(m.value)
    t.events.sort(key=lambda e: (e["date"], e["evidence_id"]))
    executions = sorted(e["date"] for e in t.events if e["role"] == "execution" and not e["problem"])
    if executions:
        for e in t.events:
            if e["role"] in ("payment", "delivery") and not e["problem"] and e["date"] < executions[0]:
                t.contradictions.append(f"Evidence #{e['evidence_id']} records a {e['role']} on {e['date']}, before the earliest "
                                        f"execution date in the record ({executions[0]}).")
    dues = {}
    for e in t.events:
        if e["role"] == "due" and not e["problem"]:
            dues.setdefault(e["date"], set()).add(e["evidence_id"])
    if len(dues) > 1:
        t.contradictions.append("Different due dates appear in the record: " + "; ".join(
            f"{d} (evidence {sorted(ids)})" for d, ids in sorted(dues.items())) + ". They may be for different payments; confirm which applies.")
    if dispute_date and t.events and dispute_date.isoformat() not in {e["date"] for e in t.events}:
        t.clarifications.append(f"The dispute date given for the case ({dispute_date.isoformat()}) does not appear in any document. "
                                "Say what happened on that date.")
    return t
