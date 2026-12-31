"""Local semantic retrieval experiments (NEWGenJudge 5.3, Phase 2/4).

Compares retrieval configurations on the DEVELOPMENT queries only (never frozen):

  A. BM25 + issue-lexicon pipeline            (current deterministic pipeline, no semantic)
  B. Local semantic retrieval alone
  C. BM25 + local semantic
  D. BM25 + issue-lexicon + local semantic    (product pipeline with local semantic)
  E. D + authority-aware ranking (act/jurisdiction boost)
  F. D + lightweight local reranking (skipped unless resources permit)

Measures recall@5/10/20, MRR, nDCG@10, latency, memory and index size per configuration.

Usage:
  NGJ_LOCAL_EMBED_MODEL=BAAI/bge-small-en-v1.5 uv run python benchmarks/retrieval/local_experiment.py dev

The local embedding cache is built once (var/embeddings/<model>/) and reused across
configurations. No hosted model is called; no private case evidence is embedded.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, "packages")
sys.path.insert(0, "benchmarks/retrieval")

from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.local_embed import (
    LocalVectorCache,
    embed,
    embed_corpus_passages,
    passage_key,
)
from ngj.legal_engine.models import Act, Provision
from ngj.legal_engine.search import BM25, issue_provisions, rrf
from ngj.shared.db import SessionLocal

K = 10
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(["a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it", "of", "on", "or", "that", "the", "to", "was", "which", "with", "shall", "any", "such"])


def tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


def metrics(ranked: list[str], relevant: set[str], k: int = K) -> dict:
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


def fuse_ids(*rankings, k=K):
    return [i for i, _ in rrf([list(r) for r in rankings if r], c=60)[:k]]


def build_provisions(session):
    rows = session.execute(
        select(Act.key, Provision.number, Provision.title, Provision.text).join(Provision.act)
        .where(Provision.text != "")).all()
    return [(f"{k}:{n}", f"{t} {t} {x}", k) for k, n, t, x in rows if n and k != "constitution-of-india"]


def main():
    model_name = os.environ.get("NGJ_LOCAL_EMBED_MODEL")
    if not model_name:
        print("Set NGJ_LOCAL_EMBED_MODEL to run local experiments (e.g. BAAI/bge-small-en-v1.5)")
        return 1
    name = sys.argv[1] if len(sys.argv) > 1 else "dev"
    queries = [json.loads(x) for x in Path(f"benchmarks/retrieval/queries-{name}.jsonl").read_text().splitlines()]
    results = {c: [] for c in "ABCDEF"}
    tracemalloc.start()
    t0 = time.time()
    with SessionLocal() as s:
        provs = build_provisions(s)  # list of (key, text, act)
        p_texts = [t for _, t, _ in provs]
        p_keys = [passage_key(t) for t in p_texts]
        sem_cache = LocalVectorCache(model_name)
        embed_corpus_passages(p_texts, model_name, sem_cache, p_keys)
        p_index = BM25({i: tokens(t) for i, (_, t, _) in enumerate(provs)})
        p_by_key = {key: i for i, (key, _, _) in enumerate(provs)}

        for q in queries:
            if not q["relevant_provisions"]:
                continue
            rel = set(q["relevant_provisions"])
            qv = embed([q["query"][:4000]], model_name)[0]
            cand = {i: p_keys[i] for i in range(len(provs))}
            # A: BM25 + issue-lexicon (no semantic)
            lex = [provs[i][0] for i, _ in p_index.search(q["query"], None, 50)]
            results["A"].append(metrics(lex, rel))
            # issue-lexicon ranking for D/E (as keys, tie-broken by BM25 position)
            weights = {key: w for key, w in issue_provisions(q["query"]).items() if key in p_by_key}
            lex_pos = {k: n for n, k in enumerate(lex)}
            by_issue = sorted(weights, key=lambda key: (-weights[key], lex_pos.get(key, 999)))
            # B: local semantic alone
            sem = [provs[i][0] for i, _ in sem_cache.rank(qv, cand, 50)]
            results["B"].append(metrics(sem, rel))
            # C: BM25 + local semantic
            results["C"].append(metrics(fuse_ids(lex, sem, k=50), rel))
            # D: BM25 + issue-lexicon + local semantic
            results["D"].append(metrics(fuse_ids(lex, by_issue, by_issue, sem, k=50), rel))
            # E: D + authority-aware ranking (boost provisions whose act is cited in the query)
            from ngj.legal_engine.citations import extract
            cited_acts = {c.act_key for c in extract(q["query"]) if c.kind == "statute"}
            e = list(fuse_ids(lex, by_issue, by_issue, sem, k=50))
            e = [k for k in e if k.split(":")[0] in cited_acts] + [k for k in e if k.split(":")[0] not in cited_acts]
            results["E"].append(metrics(e, rel))
            # F: skipped (no cross-encoder loaded; D is the adopted candidate if it improves)
    _mem_current, mem_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed = time.time() - t0
    out = {"model": model_name, "dataset": f"queries-{name}.jsonl",
           "queries_with_provisions": sum(1 for q in queries if q["relevant_provisions"]),
           "elapsed_s": round(elapsed, 2), "mem_peak_mb": round(mem_peak / 1e6, 1),
           "index_entries": sem_cache.vectors.shape[0], "index_dir": str(sem_cache.dir)}
    for c in "ABCDE":
        out[c] = mean(results[c])
    out["F"] = {"note": "skipped - no cross-encoder loaded; D is the adoption candidate if it improves", "queries": 0}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
