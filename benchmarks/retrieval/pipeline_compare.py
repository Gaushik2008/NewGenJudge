"""Compare the real product pipeline (search_provisions) with vs without local semantic.

Uses the DEVELOPMENT queries only (never frozen). Measures recall@5/10/20, MRR, nDCG@10,
latency and memory. Adoption rule: adopt local semantic only if it shows a meaningful
improvement over the current deterministic pipeline on dev queries.

Usage:
  NGJ_LOCAL_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2 .venv/bin/python \
    benchmarks/retrieval/pipeline_compare.py dev
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, "packages")

from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.local_embed import LocalVectorCache, embed_corpus_passages
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import search_provisions
from ngj.shared.db import SessionLocal

K = 10


def metrics(ranked, relevant, k=K):
    hits = [1 if r in relevant else 0 for r in ranked[:k]]
    first = next((i for i, h in enumerate(hits) if h), None)
    dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    rec20 = sum(1 if r in relevant else 0 for r in ranked[:20]) / len(relevant)
    return {"recall@5": sum(hits[:5]) / len(relevant), "recall@10": sum(hits) / len(relevant),
            "recall@20": rec20, "precision@5": sum(hits[:5]) / 5,
            "mrr": 1 / (first + 1) if first is not None else 0.0,
            "ndcg@10": dcg / ideal if ideal else 0.0}


def mean(rows):
    return {k: round(sum(r[k] for r in rows) / len(rows), 4) for k in rows[0]} | {"queries": len(rows)} if rows else {"queries": 0}


def main():
    model_name = os.environ.get("NGJ_LOCAL_EMBED_MODEL")
    if not model_name:
        print("Set NGJ_LOCAL_EMBED_MODEL")
        return 1
    name = sys.argv[1] if len(sys.argv) > 1 else "dev"
    queries = [json.loads(x) for x in Path(f"benchmarks/retrieval/queries-{name}.jsonl").read_text().splitlines()]
    tracemalloc.start()
    t0 = time.time()
    with SessionLocal() as s:
        shas = dict(s.execute(select(Provision.id, Provision.sha256).where(Provision.text != "")).all())
        acts = [k for k in s.scalars(select(Act.key)) if k != "constitution-of-india"]
        rows = s.execute(select(Provision.id, Provision.title, Provision.text).join(Provision.act).where(Provision.text != "")).all()
        prov_texts = {pid: f"{title} {title} {text}" for pid, title, text in rows}
    cache = LocalVectorCache(model_name)
    p_ids = list(prov_texts)
    p_text_list = [prov_texts[i] for i in p_ids]
    p_key_list = [shas[i] for i in p_ids]  # keyed by Provision.sha256
    embed_corpus_passages(p_text_list, model_name, cache, p_key_list)

    without, with_sem = [], []
    for q in queries:
        if not q["relevant_provisions"]:
            continue
        rel = set(q["relevant_provisions"])
        # WITHOUT local semantic
        out0 = search_provisions(s, q["query"], acts, 50, exclude_judgments={q["id"]})
        r0 = [f"{h['act_key']}:{h['number']}" for h in out0]
        without.append(metrics(r0, rel))
        # WITH local semantic fused into search_provisions
        # We replicate search_provisions fusion but with meaning_local. Simplest: call
        # search_provisions (it already includes meaning_local now) — to get WITHOUT we
        # temporarily neutralise by monkeypatching local_semantic_ranking to return [].
        import ngj.legal_engine.search as S
        orig = S.local_semantic_ranking
        S.local_semantic_ranking = lambda *a, **k: []
        try:
            out1 = search_provisions(s, q["query"], acts, 50, exclude_judgments={q["id"]})
        finally:
            S.local_semantic_ranking = orig
        r1 = [f"{h['act_key']}:{h['number']}" for h in out1]
        with_sem.append(metrics(r1, rel))

    _mem_cur, mem_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    out = {"model": model_name, "dataset": f"queries-{name}.jsonl",
           "queries": len(without), "elapsed_s": round(time.time() - t0, 2),
           "mem_peak_mb": round(mem_peak / 1e6, 1), "index_entries": cache.vectors.shape[0]}
    out["without_local_semantic"] = mean(without)
    out["with_local_semantic"] = mean(with_sem)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
