"""Embed the public legal corpus once and cache the vectors (see legal_engine/embeddings.py).

    NGJ_EMBED_MODEL=nomic-embed-text uv run python scripts/build_embeddings.py

Only statute sections and judgment pages are embedded (first 1,800 characters of each: small embedding
models have short context windows). Re-running embeds only new passages.
"""
import sys
import time

for p in ("packages",):
    sys.path.insert(0, p)
from sqlalchemy import select

from ngj import models  # noqa: F401
from ngj.legal_engine import embeddings
from ngj.legal_engine.models import Provision
from ngj.precedent_engine.models import JudgmentPage
from ngj.shared.config import get_settings
from ngj.shared.db import SessionLocal

model = get_settings().embed_model
if not model:
    raise SystemExit("set NGJ_EMBED_MODEL")
with SessionLocal() as s:
    passages = [(p.sha256, f"{p.title}. {p.text}"[:1800]) for p in s.scalars(select(Provision).where(Provision.text != ""))]
    passages += [(embeddings.passage_key(t), t[:1800]) for (t,) in s.execute(select(JudgmentPage.text)) if t.strip()]
cache = embeddings.VectorCache(model)
todo = [passages[i] for i in cache.missing([k for k, _ in passages])]
todo = list({k: (k, t) for k, t in todo}.values())
print(f"{len(passages)} passages, {len(todo)} to embed with {model}")
started = time.time()
for i in range(0, len(todo), 8):
    batch = todo[i:i + 8]
    cache.add([k for k, _ in batch], embeddings.embed([t for _, t in batch]))
    print(f"  {min(i + 8, len(todo))}/{len(todo)}  {time.time() - started:.0f}s", flush=True)
print(f"cache holds {len(cache.keys)} vectors in {cache.dir}")
