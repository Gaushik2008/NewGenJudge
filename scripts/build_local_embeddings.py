"""Build the LOCAL embedding cache for statute provisions and judgment pages (CPU, sentence-transformers).

Vectors are cached under var/embeddings/<model>/, keyed by Provision.sha256 for statutes
and by passage_key(text) for judgment pages — the same keys the runtime passes to
local_semantic_ranking — so a cache built here is hit by the runtime. Only statute sections,
judgment pages and legal issues (public legal corpus) are embedded: no case material,
statement or evidence is ever embedded or written to this cache.

A corpus fingerprint is recorded with the cache; when the corpus changes, the cache is
treated as stale and rebuilt incrementally (unchanged passages are reused).

Usage:
  NGJ_LOCAL_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2 .venv/bin/python \
    scripts/build_local_embeddings.py

Re-run when the corpus changes; unchanged passages are skipped.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.local_embed import (
    LocalVectorCache,
    corpus_fingerprint,
    embed_corpus_passages,
    passage_key,
)
from ngj.legal_engine.models import Provision
from ngj.precedent_engine.models import JudgmentPage
from ngj.shared.db import SessionLocal


def _build_statute_cache(session, model_name, cache):
    sha_of = dict(
        session.execute(select(Provision.id, Provision.sha256).where(Provision.text != "")).all()
    )
    rows = session.execute(
        select(Provision.id, Provision.title, Provision.text).join(Provision.act)
        .where(Provision.text != "")
    ).all()
    texts = {pid: f"{title} {title} {text}" for pid, title, text in rows if pid in sha_of}
    p_ids = list(texts)
    p_text_list = [texts[pid] for pid in p_ids]
    p_key_list = [sha_of[pid] for pid in p_ids]
    embed_corpus_passages(p_text_list, model_name, cache, p_key_list)
    return len(p_text_list)


def _build_judgment_cache(session, model_name, cache):
    rows = session.execute(
        select(JudgmentPage.id, JudgmentPage.text).where(JudgmentPage.text != "")
    ).all()
    texts = {pid: t for pid, t in rows}
    p_ids = list(texts)
    p_text_list = [texts[pid] for pid in p_ids]
    p_key_list = [passage_key(texts[pid]) for pid in p_ids]
    embed_corpus_passages(p_text_list, model_name, cache, p_key_list)
    return len(p_text_list)


def main() -> int:
    model_name = os.environ.get("NGJ_LOCAL_EMBED_MODEL")
    if not model_name:
        print("Set NGJ_LOCAL_EMBED_MODEL (e.g. sentence-transformers/all-MiniLM-L6-v2)")
        return 1
    fp = corpus_fingerprint()
    cache = LocalVectorCache(model_name, corpus_fp=fp)
    with SessionLocal() as s:
        n_stat = _build_statute_cache(s, model_name, cache)
        n_judg = _build_judgment_cache(s, model_name, cache)
    print(f"cached {cache.vectors.shape[0]} passage vectors for {model_name} in {cache.dir}"
          f" ({n_stat} statutes + {n_judg} judgment pages; corpus fingerprint {fp})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
