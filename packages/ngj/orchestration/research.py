"""Independent legal retrieval. Each advocate and the judge call this separately with their own
query; nothing is shared between them."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.legal_engine.search import issues, search_provisions
from ngj.precedent_engine import authority
from ngj.precedent_engine.corpus import search_judgments
from ngj.precedent_engine.models import Judgment

ACTS_BY_CATEGORY = {
    "contract": ["contract-act-1872", "specific-relief-act-1963", "sale-of-goods-act-1930", "interest-act-1978"],
    "money_recovery": ["contract-act-1872", "interest-act-1978", "sale-of-goods-act-1930", "msmed-act-2006"],
    "consumer": ["consumer-protection-act-2019", "contract-act-1872", "sale-of-goods-act-1930"],
    "rental": ["transfer-of-property-act-1882", "contract-act-1872", "specific-relief-act-1963"],
    "property": ["transfer-of-property-act-1882", "registration-act-1908", "specific-relief-act-1963", "stamp-act-1899"],
    "construction": ["rera-2016", "consumer-protection-act-2019", "contract-act-1872"],
    "partnership": ["partnership-act-1932", "contract-act-1872"],
}


# State packs: Acts that apply only in one State, added to retrieval when the dispute is connected with it.
# Adding a State is a new entry here plus its packs; nothing else changes.
STATE_ACTS = {
    "tamil nadu": {"rental": ["tn-tenancy-act-2017"], "property": ["madras-city-civil-court-act-1892"],
                   "*": ["madras-city-civil-court-act-1892"]},
}


def acts_for(category: str, state: str | None) -> list[str] | None:
    base = ACTS_BY_CATEGORY.get(category)
    pack = STATE_ACTS.get((state or "").strip().lower(), {})
    extra = pack.get(category, [])
    return (base or []) + extra if base or extra else None


def research(session: Session, query: str, category: str, state: str | None = None, *,
             decided_before: date | None = None, exclude_judgments: frozenset[str] = frozenset(),
             k_statutes: int = 6, k_judgments: int = 4) -> dict:
    statutes = [{"act_key": h["act_key"], "number": h["number"], "title": h["title"], "act_title": h["act_title"],
                 "text": h["text"], "source_url": h["source_url"], "score": h["score"], "matched_on": h["matched_on"]}
                for h in search_provisions(session, query, acts_for(category, state), k_statutes + 2,
                                           decided_before=decided_before, exclude_judgments=exclude_judgments)
                # Constitutional provisions are not applied mechanically to private disputes: never auto-retrieved.
                if h["number"] and h["act_key"] != "constitution-of-india"][:k_statutes]
    judgments = search_judgments(session, query, decided_before=decided_before,
                                 exclude_keys=set(exclude_judgments), k=k_judgments)
    by_key = {j.key: j for j in session.scalars(select(Judgment).where(Judgment.key.in_([h["key"] for h in judgments])))}
    for h in judgments:
        h["authority"] = authority.classify(by_key[h["key"]], state, session).dict()
    return {"query": query[:500], "issues": [name for name, _ in issues(query)[:6]], "statutes": statutes, "judgments": judgments}
