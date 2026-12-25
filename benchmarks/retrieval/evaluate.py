"""Compare plain BM25, the retrieval the product uses, and (optionally) semantic and hybrid retrieval.

    uv run python benchmarks/retrieval/evaluate.py dev       # queries-dev.jsonl: used while tuning
    uv run python benchmarks/retrieval/evaluate.py frozen    # queries-frozen.jsonl: never tuned against
    uv run python benchmarks/retrieval/evaluate.py v1        # queries.jsonl: the first 50, with their original labels

"bm25" is the retrieval before this work (kept here as the baseline). "pipeline" calls the
functions the product calls: search_provisions and search_judgments, with the query's own
judgment excluded and nothing decided on or after it used.
    NGJ_LLM_BASE_URL=http://localhost:11434/v1 NGJ_EMBED_MODEL=nomic-embed-text:latest uv run python benchmarks/retrieval/evaluate.py

Statute task: rank provisions for the query (all Acts). Judgment task: rank judgments decided
before the query case, the query case excluded. Semantic vectors: one per provision (title +
text) and one per judgment (the reporter's headnote), embedded once and cached.
Writes benchmarks/results/retrieval.json.
"""
import json
import math
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine import embeddings
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import BM25, issue_provisions, search_provisions, tokens
from ngj.precedent_engine.corpus import search_judgments
from ngj.precedent_engine.models import Judgment, JudgmentHolding, JudgmentPage
from ngj.shared.config import get_settings
from ngj.shared.db import SessionLocal

K = 10


def metrics(ranked: list[str], relevant: set[str]) -> dict:
    hits = [1 if r in relevant else 0 for r in ranked[:K]]
    first = next((i for i, h in enumerate(hits) if h), None)
    dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), K)))
    return {"recall@5": sum(hits[:5]) / len(relevant), "recall@10": sum(hits) / len(relevant), "precision@5": sum(hits[:5]) / 5,
            "mrr": 1 / (first + 1) if first is not None else 0.0, "ndcg@10": dcg / ideal if ideal else 0.0}


def mean(rows: list[dict]) -> dict:
    return {k: round(sum(r[k] for r in rows) / len(rows), 3) for k in rows[0]} | {"queries": len(rows)} if rows else {"queries": 0}


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "dev"
    dataset = "benchmarks/retrieval/queries.jsonl" if name == "v1" else f"benchmarks/retrieval/queries-{name}.jsonl"
    queries = [json.loads(line) for line in Path(dataset).read_text().splitlines()]
    model = get_settings().embed_model
    with SessionLocal() as s:
        provs = [(f"{k}:{n}", f"{t} {t} {x}") for k, n, t, x in s.execute(
            select(Act.key, Provision.number, Provision.title, Provision.text).join(Provision.act).where(Provision.text != ""))
            if n and k != "constitution-of-india"]
        judgments = {j.key: j for j in s.scalars(select(Judgment))}
        pages = [(jk, text) for jk, text in s.execute(select(Judgment.key, JudgmentPage.text).join(JudgmentPage.judgment))]
        heads = {judgments_key: text for judgments_key, text in s.execute(
            select(Judgment.key, JudgmentHolding.text).join(JudgmentHolding, JudgmentHolding.judgment_id == Judgment.id)
            .where(JudgmentHolding.kind == "reporter_headnote_summary"))}
    p_index = BM25({i: tokens(text) for i, (_, text) in enumerate(provs)})
    j_index = BM25({i: tokens(text) for i, (_, text) in enumerate(pages)})
    vec = None
    if model:
        cache = embeddings.VectorCache(model)
        texts = [t[:1800] for _, t in provs] + [heads[k][:1800] for k in heads]
        keys = [embeddings.passage_key(t) for t in texts]
        todo = sorted({keys[i]: texts[i] for i in cache.missing(keys)}.items())
        for i in range(0, len(todo), 8):
            cache.add([k for k, _ in todo[i:i + 8]], embeddings.embed([t for _, t in todo[i:i + 8]]))
        vec = cache
        print(f"embedded {len(todo)} new passages with {model}", flush=True)
    out = {"statutes": {}, "judgments": {}}
    rows = {task: {"bm25": [], "pipeline": [], "semantic": [], "hybrid": []} for task in out}
    session, misses = SessionLocal(), Counter()
    every_act = [k for k in {p.split(":")[0] for p, _ in provs}]
    for q in queries:
        qv = embeddings.embed([q["query"][:1800]])[0] if vec else None
        if q["relevant_provisions"]:
            rel = set(q["relevant_provisions"])
            lex = [provs[i][0] for i, _ in p_index.search(q["query"], None, 50)]
            rows["statutes"]["bm25"].append(metrics(lex, rel))
            deep = [f"{h['act_key']}:{h['number']}" for h in search_provisions(session, q["query"], every_act, 50, exclude_judgments={q["id"]})]
            rows["statutes"]["pipeline"].append(metrics(deep, rel))
            named = set(issue_provisions(q["query"]))
            for label in rel:   # where each labelled provision ended up, and why it was missed if it was
                rank = deep.index(label) + 1 if label in deep else None
                misses[("found in the top 10" if rank and rank <= K else
                        "poor ranking: retrieved at 11-50" if rank else
                        "poor ranking: issue recognised, provision still outside the top 50" if label in named else
                        "terminology or query: the facts never name the issue and share no words with the provision")] += 1
            if vec:
                sem = [provs[i][0] for i, _ in vec.rank(qv, {i: embeddings.passage_key(t[:1800]) for i, (_, t) in enumerate(provs)}, 50)]
                rows["statutes"]["semantic"].append(metrics(sem, rel))
                order = {name: n for n, name in enumerate(dict.fromkeys(lex + sem))}
                fused = embeddings.fuse([order[x] for x in lex], [order[x] for x in sem], k=K)
                names = list(order)
                rows["statutes"]["hybrid"].append(metrics([names[i] for i, _ in fused], rel))
        if q["relevant_judgments"]:
            rel, cutoff = set(q["relevant_judgments"]), date.fromisoformat(q["decided"])
            ok = {k for k, j in judgments.items() if j.decision_date < cutoff and k != q["id"]}
            allowed = {i for i, (jk, _) in enumerate(pages) if jk in ok}
            lex = list(dict.fromkeys(pages[i][0] for i, _ in j_index.search(q["query"], allowed, 300)))[:50]
            rows["judgments"]["bm25"].append(metrics(lex, rel))
            rows["judgments"]["pipeline"].append(metrics([h["key"] for h in search_judgments(
                session, q["query"], decided_before=cutoff, exclude_keys={q["id"]}, k=K)], rel))
            if vec:
                cands = {n: embeddings.passage_key(heads[k][:1800]) for n, k in enumerate(heads) if k in ok}
                names_h = list(heads)
                sem = [names_h[i] for i, _ in vec.rank(qv, cands, 50)]
                rows["judgments"]["semantic"].append(metrics(sem, rel))
                order = {name: n for n, name in enumerate(dict.fromkeys(lex + sem))}
                fused = embeddings.fuse([order[x] for x in lex], [order[x] for x in sem], k=K)
                names = list(order)
                rows["judgments"]["hybrid"].append(metrics([names[i] for i, _ in fused], rel))
    for task in out:
        out[task] = {cfg: mean(r) for cfg, r in rows[task].items() if r}
    result = {"dataset": dataset, "queries": len(queries), "k": K, "embedding_model": model or None,
              "corpus": {"provisions": len(provs), "judgments": len(judgments), "judgment_pages": len(pages), "headnotes": len(heads)},
              "results": out, "statute_labels_by_outcome": dict(misses),
              "labels": "Provisions named in the reporter's headnote; earlier corpus judgments the report cites. Proxy labels: "
                        "recall against them is a lower bound, and uncited or unnamed items may also be relevant.",
              "semantic_note": "Semantic ranking of judgments uses one vector per judgment (its headnote), not per page."}
    Path(f"benchmarks/results/retrieval-{name}.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result["results"], indent=1))


if __name__ == "__main__":
    main()
