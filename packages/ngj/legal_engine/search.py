"""Statute retrieval: BM25 over provisions, fused with two other rankings.

1. BM25 over heading and text (the heading counted twice).
2. The legal issue lexicon (legal_data/lexicon/concepts.json): the words people use for an issue
   ("delay condonation", "refuses to refund") mapped to the provisions that deal with it.
3. How courts talk about a section: the passages of corpus judgments that cite it.
A provision cited by number in the query ("section 74 of the Contract Act") is put first.
The three rankings are combined by reciprocal rank fusion. Measured on held-out queries in
benchmarks/retrieval; stemming, Act priors, query splitting and other BM25 parameters were
tried on the development queries and did not help, so they are not here.

shortcut: the index lives in process memory and is rebuilt when the corpus changes; move to
PostgreSQL full-text + pgvector when the corpus passes roughly 50k passages.
"""
import json
import math
import re
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngj.legal_engine import embeddings
from ngj.legal_engine.local_embed import corpus_fingerprint, local_semantic_ranking
from ngj.legal_engine.models import Act, Provision
from ngj.shared.config import get_settings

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


@lru_cache
def lexicon() -> dict:
    data = json.loads(Path("legal_data/lexicon/concepts.json").read_text())
    for c in data["concepts"]:
        c["pattern"] = re.compile("|".join(r"\b" + re.escape(t) for t in c["triggers"]))
    return data


def issues(query: str) -> list[tuple[str, float]]:
    """Legal issues the query raises, strongest first: (concept name, weight). A longer trigger
    phrase counts for more than a single word, and repeats add little."""
    q, lex, out = query.lower(), lexicon(), []
    for short, long in lex["abbreviations"].items():
        q = re.sub(rf"(?<![a-z]){re.escape(short)}(?![a-z])", f" {long} ", q)
    q = re.sub(r"\s+", " ", q)
    for c in lex["concepts"]:
        found = Counter(c["pattern"].findall(q))
        if found:
            out.append((c["concept"], sum(len(t.split()) * (1 + math.log(n)) for t, n in found.items())))
    return sorted(out, key=lambda x: -x[1])


def issue_provisions(query: str) -> dict[str, float]:
    """'act-key:number' -> weight, from the issues the query raises. Earlier in a concept's list = more central."""
    by_name, out = {c["concept"]: c["provisions"] for c in lexicon()["concepts"]}, {}
    for name, weight in issues(query):
        for rank, key in enumerate(by_name[name]):
            out[key] = out.get(key, 0.0) + weight / (1 + 0.15 * rank)
    return out


def rrf(rankings: list[list], c: int = 60) -> list[tuple]:
    score: dict = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            score[doc] = score.get(doc, 0.0) + 1.0 / (c + rank + 1)
    return sorted(score.items(), key=lambda x: -x[1])


_cache: tuple[tuple, BM25, dict] | None = None
_contexts: tuple[tuple, BM25, list] | None = None


def _context_index(session: Session) -> tuple[BM25, list]:
    """Passages of corpus judgments that cite a provision by number, each kept with the provision
    and the judgment it came from (so a replay can leave out the target and anything later).

    shortcut: found by regex on every page and held in memory, a few seconds at first use;
    store them in a table at load time when the judgment corpus passes a few thousand."""
    global _contexts
    from ngj.legal_engine.citations import resolve_act, statutes_in
    from ngj.precedent_engine.models import Judgment, JudgmentPage
    stamp = (*session.execute(select(func.count(JudgmentPage.id), func.max(JudgmentPage.id))).one(), session.scalar(select(func.count(Provision.id))))
    if _contexts is None or _contexts[0] != stamp:
        known = {(k, n): i for i, k, n in session.execute(select(Provision.id, Act.key, Provision.number).join(Provision.act))}
        acts: dict[str, str | None] = {}
        rows, docs = [], {}
        for key, decided, text in session.execute(select(Judgment.key, Judgment.decision_date, JudgmentPage.text).join(JudgmentPage.judgment)):
            flat = re.sub(r"\s+", " ", text)
            for c in statutes_in(flat):
                if c.act_key not in acts:
                    act = resolve_act(session, c.act_key)
                    acts[c.act_key] = act.key if act else None
                pid = known.get((acts[c.act_key], c.number))
                if pid is not None:
                    docs[len(rows)] = tokens(flat[max(0, c.start - 300):c.start + 400])
                    rows.append((pid, key, decided))
        _contexts = (stamp, BM25(docs), rows)
    return _contexts[1], _contexts[2]





def _index(session: Session) -> tuple[BM25, dict]:
    global _cache
    stamp = tuple(session.execute(select(func.count(Provision.id), func.max(Provision.id))).one())
    if _cache is None or _cache[0] != stamp:
        rows = session.execute(select(Provision.id, Provision.title, Provision.text, Act.key, Provision.number).join(Provision.act)).all()
        # title counted twice: a section heading is the best single signal of what it is about
        _cache = (stamp, BM25({i: tokens(f"{title} {title} {text}") for i, title, text, _, _ in rows}),
                  {f"{key}:{number}": i for i, _, _, key, number in rows if number})
    return _cache[1], _cache[2]


def search_provisions(session: Session, query: str, act_keys: list[str] | None = None, k: int = 10, *,
                      decided_before: date | None = None, exclude_judgments: frozenset[str] | set[str] = frozenset()) -> list[dict]:
    """`decided_before` and `exclude_judgments` limit which judgments' language may inform the
    ranking, so a historical replay learns nothing from the target decision or later ones."""
    from ngj.legal_engine.citations import extract, resolve_act
    allowed = None
    if act_keys:
        allowed = set(session.scalars(
            select(Provision.id).join(Act).where(Act.key.in_(act_keys))))
    index, by_key = _index(session)
    ok = (lambda i: allowed is None or i in allowed)
    depth = max(100, k * 3)
    text = [i for i, _ in index.search(query, allowed, depth)]
    position = {i: n for n, i in enumerate(text)}
    weights = {by_key[key]: w for key, w in issue_provisions(query).items() if key in by_key and ok(by_key[key])}
    by_issue = sorted(weights, key=lambda i: (-weights[i], position.get(i, depth)))
    contexts, rows = _context_index(session)
    usable = {n for n, (pid, key, decided) in enumerate(rows)
              if ok(pid) and key not in exclude_judgments and (decided_before is None or decided < decided_before)}
    best: dict[int, list[float]] = {}
    for n, score in contexts.search(query, usable, 300):
        best.setdefault(rows[n][0], []).append(score)
    by_courts = sorted(best, key=lambda i: -sum(best[i][:3]))
    shas = dict(session.execute(select(Provision.id, Provision.sha256).where(Provision.text != "")).all())
    if allowed is not None:
        shas = {i: h for i, h in shas.items() if i in allowed}
    meaning = embeddings.semantic_ranking(query, shas, k * 3)   # [] unless hosted semantic retrieval is switched on
    meaning_local = local_semantic_ranking(query, shas, k * 3, get_settings().local_embed_model,
                                           corpus_fp=corpus_fingerprint()) \
        if get_settings().local_embed_model else []
    # Reciprocal-rank fusion over the retained rankings. The legal-issue lexicon is the
    # strongest semantic signal (it maps the query's issue to the provisions that deal with
    # it), so it is weighted twice. Local semantic similarity (when NGJ_LOCAL_EMBED_MODEL is
    # set) is an additional signal; similarity is not legal applicability, so it never
    # displaces a provision named in the query or strongly word-matched.
    hits = rrf([r for r in (text, by_issue, by_issue, by_courts, meaning, meaning_local) if r])
    named = []
    for c in extract(query):
        act = resolve_act(session, c.act_key) if c.kind == "statute" else None
        pid = by_key.get(f"{act.key}:{c.number}") if act else None
        if pid is not None and ok(pid) and pid not in named:
            named.append(pid)
    hits = ([(i, 1.0) for i in named] + [(i, s) for i, s in hits if i not in named])[:k]
    why = {i: [w for w, r in (("named in the query", named), ("wording", text), ("legal issue", by_issue), ("cited by courts on similar facts", by_courts),
                              ("meaning", meaning), ("local semantic", meaning_local)) if i in r] for i, _ in hits}
    by_id = {p.id: p for p in session.scalars(select(Provision).where(Provision.id.in_([i for i, _ in hits])))}
    return [{"score": round(score, 3), "matched_on": why[i], **provision_dict(by_id[i])} for i, score in hits]


def provision_dict(p: Provision, full: bool = False) -> dict:
    data = {
        "id": p.id, "act_key": p.act.key, "act_title": p.act.title, "number": p.number, "title": p.title,
        "text": p.text if full else p.text[:400], "source_url": p.source_url, "sha256": p.sha256,
        "verified_on": p.act.retrieved_at.date().isoformat(),
    }
    return data
