"""Find legal citations in text and check statute citations against the verified corpus.

A citation is 'verified' only when the Act and the provision number both exist in the corpus.
Nothing here judges whether the provision is relevant; that is a separate question.
"""
import re
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.legal_engine.models import Act, Provision

# Short names lawyers actually write. Full titles are matched from the corpus itself.
ALIASES = {
    "cpc": "cpc-1908", "code of civil procedure": "cpc-1908", "contract act": "contract-act-1872",
    "specific relief act": "specific-relief-act-1963", "limitation act": "limitation-act-1963",
    "bsa": "bsa-2023", "bharatiya sakshya adhiniyam": "bsa-2023",
    "consumer protection act": "consumer-protection-act-2019",
    "arbitration act": "arbitration-act-1996", "arbitration and conciliation act": "arbitration-act-1996",
    "mediation act": "mediation-act-2023", "commercial courts act": "commercial-courts-act-2015",
    "interest act": "interest-act-1978", "transfer of property act": "transfer-of-property-act-1882",
    "tp act": "transfer-of-property-act-1882", "registration act": "registration-act-1908",
    "stamp act": "stamp-act-1899", "sale of goods act": "sale-of-goods-act-1930",
    "partnership act": "partnership-act-1932", "msmed act": "msmed-act-2006", "rera": "rera-2016",
    "it act": "it-act-2000", "information technology act": "it-act-2000", "dpdp act": "dpdp-act-2023",
    "legal services authorities act": "legal-services-authorities-act-1987",
    "c p c": "cpc-1908", "civil procedure code": "cpc-1908", "sra": "specific-relief-act-1963", "soga": "sale-of-goods-act-1930",
    "cpa": "consumer-protection-act-2019", "tpa": "transfer-of-property-act-1882", "t p act": "transfer-of-property-act-1882",
    "a c act": "arbitration-act-1996", "msme act": "msmed-act-2006", "real estate act": "rera-2016",
    "sakshya adhiniyam": "bsa-2023", "tamil nadu tenancy act": "tn-tenancy-act-2017", "tn tenancy act": "tn-tenancy-act-2017",
}

_STATUTE = re.compile(
    r"\b(?:Section|Sec\.|S\.|s\.|u/s)\s*(?P<num>\d+[A-Z]{0,2})(?P<sub>(?:\s*\(\w+\))*)\s+"
    r"(?:of|,)\s+(?:the\s+)?(?P<act>[A-Z][A-Za-z,()&\s]*?(?:Act|Adhiniyam|Code|Procedure)(?:,?\s*\d{4})?|CPC|C\.P\.C\.?|BSA|RERA|SRA|TPA|CPA|SOGA)",
)
_ARTICLE = re.compile(r"\bArticle\s+(?P<num>\d+[A-Z]?)\b")
# Reports write SCR citations many ways: [1964] 1 S.C.R. 515, (1964) 1 SCR 515, 1964 SCR (1) 515,
# 1970 (1) SCR 928, [1993] Supp. 3 SCR 615, [1970]1 SCR928. Volume may sit before or after "SCR".
SCR_PATTERN = re.compile(r"(?<!\d)(\d{4})\s*[\])]?\s*((?:supp\.?|\(?\s*\d{1,2}\s*\)?|\s)*)S\.?\s?C\.?\s?R\.?\s*"
                  r"((?:supp\.?|\(\s*\d{1,2}\s*\)|\s)*)(\d{1,4})(?!\d)", re.IGNORECASE)
_CASE = [
    ("SCC", re.compile(r"\(\d{4}\)\s*\d+\s+SCC\s+\d+")),
    ("AIR", re.compile(r"\bAIR\s+\d{4}\s+[A-Z][A-Za-z]*\s+\d+")),
    ("SCR", SCR_PATTERN),
    ("INSC", re.compile(r"\b\d{4}\s*(?::|\s)\s*INSC\s*(?::|\s)\s*\d+")),
    ("SCC OnLine", re.compile(r"\b\d{4}\s+SCC\s+OnLine\s+[A-Za-z]+\s+\d+")),
]


@dataclass
class Citation:
    kind: str  # statute | article | case
    raw: str
    start: int
    act_key: str | None = None
    number: str | None = None
    status: str = "unverified"  # verified | unknown_act | unknown_provision | unverified
    provision_id: int | None = None
    source_url: str | None = None

    def dict(self):
        return asdict(self)


def normalize_act(name: str) -> str:
    name = re.sub(r"[^a-z0-9 ]", " ", name.lower())
    return re.sub(r"\s+", " ", re.sub(r"^\s*the\s+", "", name)).strip()


def resolve_act(session: Session, name: str) -> Act | None:
    wanted = normalize_act(name)
    acts = session.scalars(select(Act)).all()
    for act in acts:
        if normalize_act(act.title).rstrip(". ") == wanted:
            return act
    no_year = re.sub(r"\s*\d{4}$", "", wanted)
    year = re.search(r"(\d{4})$", wanted)
    key = ALIASES.get(no_year)
    # "Indian Contract Act" style: drop a leading "indian"
    key = key or ALIASES.get(re.sub(r"^indian\s+", "", no_year))
    act = next((a for a in acts if a.key == key), None)
    if act and year and act.act_year and int(year.group(1)) != act.act_year:
        return None  # right name, wrong year: a different (or invented) Act
    return act


def statutes_in(text: str) -> list[Citation]:
    """Statute citations only: a fraction of the cost of extract(), for scanning the whole corpus."""
    return [Citation("statute", m.group(0).strip(), m.start(), number=m.group("num"), act_key=m.group("act").strip())
            for m in _STATUTE.finditer(text)]


def extract(text: str) -> list[Citation]:
    found = statutes_in(text)
    found += [Citation("article", m.group(0), m.start(), number=m.group("num")) for m in _ARTICLE.finditer(text)]
    for _, pattern in _CASE:
        found += [Citation("case", m.group(0), m.start()) for m in pattern.finditer(text)]
    return sorted(found, key=lambda c: c.start)


def verify(session: Session, text: str) -> list[Citation]:
    citations = extract(text)
    for c in citations:
        if c.kind == "case":
            from ngj.precedent_engine.corpus import find_by_citation  # local: avoids an import cycle
            j = find_by_citation(session, c.raw)
            if j is not None:
                c.status, c.act_key, c.source_url = "verified", j.key, j.source.get("origin")
            else:
                c.status = "not_in_corpus"  # may be real; this corpus cannot confirm it
            continue
        if c.kind == "article":
            # Only selected Articles are in the corpus, so a miss means "cannot confirm", not "invented".
            p = session.scalar(select(Provision).join(Provision.act).where(
                Act.key == "constitution-of-india", Provision.number == c.number))
            c.act_key = "constitution-of-india"
            if p is not None:
                c.status, c.provision_id, c.source_url = "verified", p.id, p.source_url
            else:
                c.status = "not_in_corpus"
            continue
        act = resolve_act(session, c.act_key or "")
        if act is None:
            c.status, c.act_key = "unknown_act", None
            continue
        c.act_key = act.key
        provision = session.scalar(select(Provision).where(Provision.act_id == act.id, Provision.number == c.number))
        if provision is None:
            c.status = "unknown_provision"
        else:
            c.status, c.provision_id, c.source_url = "verified", provision.id, provision.source_url
    return citations
