"""Optional semantic retrieval over the PUBLIC legal corpus, fused with BM25.

Vectors are computed once by `scripts/build_embeddings.py` and cached on disk under
var/embeddings/, keyed by the SHA-256 of each passage, so they survive restarts and are never
recomputed for unchanged text. Only statute sections and judgment pages are embedded: no case
material, statement or evidence is ever sent to the embedding model or written to this cache.
A query (issue text plus a party's non-confidential statement) is embedded at search time when
`NGJ_EMBED_MODEL` is set; without it, or without a cache, search is BM25 only.
"""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import httpx
import numpy as np

from ngj.shared.config import get_settings

CACHE = Path("var/embeddings")


def passage_key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def embed(texts: list[str], client: httpx.Client | None = None) -> np.ndarray:
    s = get_settings()
    r = (client or httpx.Client(timeout=300)).post(
        f"{s.llm_base_url.rstrip('/')}/embeddings", json={"model": s.embed_model, "input": texts},
        headers={"Authorization": f"Bearer {s.llm_api_key}"} if s.llm_api_key else {})
    r.raise_for_status()
    v = np.array([d["embedding"] for d in r.json()["data"]], dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=1, keepdims=True), 1e-9, None)


class VectorCache:
    """{passage sha -> unit vector} for one model, stored as vectors.npy + keys.json."""

    def __init__(self, model: str, root: Path = CACHE):
        self.dir = root / model.replace("/", "_").replace(":", "_")
        self.keys: list[str] = json.loads((self.dir / "keys.json").read_text()) if (self.dir / "keys.json").exists() else []
        self.vectors = np.load(self.dir / "vectors.npy") if self.keys else np.zeros((0, 1), dtype=np.float32)
        self.row = {k: i for i, k in enumerate(self.keys)}

    def missing(self, keys: list[str]) -> list[int]:
        return [i for i, k in enumerate(keys) if k not in self.row]

    def add(self, keys: list[str], vectors: np.ndarray) -> None:
        self.vectors = vectors if not self.keys else np.vstack([self.vectors, vectors])
        self.keys += keys
        self.row = {k: i for i, k in enumerate(self.keys)}
        self.dir.mkdir(parents=True, exist_ok=True)
        np.save(self.dir / "vectors.npy", self.vectors)
        (self.dir / "keys.json").write_text(json.dumps(self.keys))

    def rank(self, query: np.ndarray, candidates: dict[int, str], k: int) -> list[tuple[int, float]]:
        """candidates: {document id: passage sha}. Cosine similarity, best first."""
        ids = [i for i, key in candidates.items() if key in self.row]
        if not ids:
            return []
        scores = self.vectors[[self.row[candidates[i]] for i in ids]] @ query
        order = np.argsort(-scores)[:k]
        return [(ids[j], float(scores[j])) for j in order]


@lru_cache(maxsize=2)
def cache_for(model: str) -> VectorCache:
    return VectorCache(model)


def fuse(*rankings: list[int], k: int, c: int = 60) -> list[tuple[int, float]]:
    """Reciprocal rank fusion. A document found by both rankings is counted once, with both scores."""
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            score[doc] = score.get(doc, 0.0) + 1.0 / (c + rank + 1)
    return sorted(score.items(), key=lambda x: -x[1])[:k]


def semantic_ranking(query: str, candidates: dict[int, str], k: int) -> list[int]:
    """Ids ranked by meaning, or [] when semantic search is off, uncached or the embedder is down."""
    model = get_settings().embed_model
    if not model:
        return []
    cache = cache_for(model)
    if not cache.keys:
        return []
    try:
        q = embed([query[:4000]])[0]
    except (httpx.HTTPError, KeyError, ValueError):
        return []  # retrieval degrades to BM25; it never fails a proceeding
    return [i for i, _ in cache.rank(q, candidates, k)]
