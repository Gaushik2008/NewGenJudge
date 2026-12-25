"""Independent legal retrieval. Each advocate and the judge call this separately with their own
query; nothing is shared between them."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ngj.legal_engine.search import search_provisions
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


def research(session: Session, query: str, category: str, state: str | None = None, *,
             decided_before: date | None = None, exclude_judgments: frozenset[str] = frozenset(),
             k_statutes: int = 6, k_judgments: int = 4) -> dict:
    statutes = [{"act_key": h["act_key"], "number": h["number"], "title": h["title"], "act_title": h["act_title"],
                 "text": h["text"], "source_url": h["source_url"], "score": h["score"]}
                for h in search_provisions(session, query, ACTS_BY_CATEGORY.get(category), k_statutes + 2)
                # Constitutional provisions are not applied mechanically to private disputes: never auto-retrieved.
                if h["number"] and h["act_key"] != "constitution-of-india"][:k_statutes]
    judgments = search_judgments(session, query, decided_before=decided_before,
                                 exclude_keys=set(exclude_judgments), k=k_judgments)
    by_key = {j.key: j for j in session.scalars(select(Judgment).where(Judgment.key.in_([h["key"] for h in judgments])))}
    for h in judgments:
        h["authority"] = authority.classify(by_key[h["key"]], state).dict()
    return {"query": query[:500], "statutes": statutes, "judgments": judgments}
