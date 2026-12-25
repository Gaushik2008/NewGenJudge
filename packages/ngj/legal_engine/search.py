"""BM25 over statute provisions.

shortcut: the index lives in process memory and is rebuilt when the corpus changes; move to
PostgreSQL full-text + pgvector when the corpus passes roughly 50k passages.
"""
import math
import re
from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngj.legal_engine import embeddings
from ngj.legal_engine.models import Act, Provision

_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(["a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "which", "with", "shall", "any", "such"])


def tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


class BM25:
    """Inverted index: a query touches only the documents that contain one of its terms."""

    def __init__(self, docs: dict[int, list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.length = {i: len(t) for i, t in docs.items()}
        self.avg = (sum(self.length.values()) / len(docs)) if docs else 0.0
        self.postings: dict[str, dict[int, int]] = {}
        for i, toks in docs.items():
            for term, f in Counter(toks).items():
                self.postings.setdefault(term, {})[i] = f
        n = len(docs)
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.postings.items()}

    def search(self, query: str, allowed: set[int] | None = None, k: int = 10) -> list[tuple[int, float]]:
        scores: dict[int, float] = {}
        for term in set(tokens(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc, f in self.postings[term].items():
                if allowed is not None and doc not in allowed:
                    continue
                norm = f + self.k1 * (1 - self.b + self.b * self.length[doc] / self.avg)
                scores[doc] = scores.get(doc, 0.0) + idf * f * (self.k1 + 1) / norm
        return sorted(scores.items(), key=lambda x: -x[1])[:k]


_cache: tuple[tuple, BM25] | None = None


def _index(session: Session) -> BM25:
    global _cache
    stamp = tuple(session.execute(select(func.count(Provision.id), func.max(Provision.id))).one())
    if _cache is None or _cache[0] != stamp:
        rows = session.execute(select(Provision.id, Provision.title, Provision.text)).all()
        # title counted twice: a section heading is the best single signal of what it is about
        _cache = (stamp, BM25({i: tokens(f"{title} {title} {text}") for i, title, text in rows}))
    return _cache[1]


def search_provisions(session: Session, query: str, act_keys: list[str] | None = None, k: int = 10) -> list[dict]:
    allowed = None
    if act_keys:
        allowed = set(session.scalars(
            select(Provision.id).join(Act).where(Act.key.in_(act_keys))))
    hits = _index(session).search(query, allowed, k * 3)
    shas = dict(session.execute(select(Provision.id, Provision.sha256).where(Provision.text != "")).all())
    if allowed is not None:
        shas = {i: h for i, h in shas.items() if i in allowed}
    meaning = embeddings.semantic_ranking(query, shas, k * 3)
    # With no semantic ranking this is BM25 order unchanged; with one, the two are fused and de-duplicated.
    hits = embeddings.fuse([i for i, _ in hits], meaning, k=k) if meaning else hits[:k]
    by_id = {p.id: p for p in session.scalars(select(Provision).where(Provision.id.in_([i for i, _ in hits])))}
    return [{"score": round(score, 3), **provision_dict(by_id[i])} for i, score in hits]


def provision_dict(p: Provision, full: bool = False) -> dict:
    data = {
        "id": p.id, "act_key": p.act.key, "act_title": p.act.title, "number": p.number, "title": p.title,
        "text": p.text if full else p.text[:400], "source_url": p.source_url, "sha256": p.sha256,
        "verified_on": p.act.retrieved_at.date().isoformat(),
    }
    return data
