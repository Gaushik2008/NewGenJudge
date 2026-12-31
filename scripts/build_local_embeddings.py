"""Build the LOCAL embedding cache for statute provisions (CPU, sentence-transformers).

Vectors are cached under var/embeddings/<model>/, keyed by Provision.sha256 — the same
key search_provisions passes to local_semantic_ranking — so a cache built here is hit by
the runtime. Only statute sections (public legal corpus) are embedded: no case material,
statement or evidence is ever embedded or written to this cache.

Usage:
  NGJ_LOCAL_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2 .venv/bin/python \
    scripts/build_local_embeddings.py

Re-run when the corpus changes; unchanged passages are skipped (cache is keyed by
Provision.sha256, so a changed section is re-embedded).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "packages")
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine.local_embed import LocalVectorCache, embed_corpus_passages
from ngj.legal_engine.models import Provision
from ngj.shared.db import SessionLocal


def main() -> int:
    model_name = os.environ.get("NGJ_LOCAL_EMBED_MODEL")
    if not model_name:
        print("Set NGJ_LOCAL_EMBED_MODEL (e.g. sentence-transformers/all-MiniLM-L6-v2)")
        return 1
    with SessionLocal() as s:
        sha_of = dict(s.execute(select(Provision.id, Provision.sha256).where(Provision.text != "")).all())
        rows = s.execute(
            select(Provision.id, Provision.title, Provision.text).join(Provision.act)
            .where(Provision.text != "")).all()
        texts = {pid: f"{title} {title} {text}" for pid, title, text in rows if pid in sha_of}
    cache = LocalVectorCache(model_name)
    p_ids = list(texts)
    p_text_list = [texts[pid] for pid in p_ids]
    p_key_list = [sha_of[pid] for pid in p_ids]
    embed_corpus_passages(p_text_list, model_name, cache, p_key_list)
    print(f"cached {cache.vectors.shape[0]} passage vectors for {model_name} in {cache.dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
