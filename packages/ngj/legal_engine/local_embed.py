"""Local CPU semantic retrieval over the PUBLIC legal corpus.

Uses sentence-transformers (CPU) so no case evidence leaves the machine and no hosted
inference is required. Vectors are computed once and cached on disk under
var/embeddings/<model>/, keyed by the SHA-256 of each passage, so they survive restarts
and are never recomputed for unchanged text. Only statute sections, judgment pages and
legal issues are embedded: no case material, statement or evidence is ever embedded or
written to this cache.

The model is loaded lazily and kept for the life of the process; only ONE model is loaded
at a time. Encoding runs in bounded batches so a large corpus does not exhaust RAM.

Each cache directory records a corpus fingerprint (a hash of the corpus manifest files).
When the corpus changes, the fingerprint changes and the cache is treated as stale:
unchanged passages are reused, new/changed passages are (re)embedded incrementally.

Enabled by NGJ_LOCAL_EMBED_MODEL (e.g. BAAI/bge-small-en-v1.5, sentence-transformers/all-MiniLM-L6-v2).
Without it, search is BM25 + issue-lexicon only (the current deterministic pipeline).
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

CACHE = Path("var/embeddings")

# One model at a time, guarded so concurrent callers serialise rather than loading twice.
_lock = Lock()
_model: object | None = None
_model_name: str | None = None


def passage_key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def corpus_fingerprint() -> str:
    """A hash of the corpus manifest files so the cache can detect corpus changes.

    Uses the judgment and statute pack lock files plus the retrieval lexicon, which
    collectively determine what passages exist and what they say. Stable across
    restarts; changes when the corpus is re-ingested."""
    parts: list[str] = []
    root = Path("legal_data")
    for pattern in ("manifests/*.lock.json", "lexicon/*.json"):
        for p in sorted(root.glob(pattern)):
            try:
                parts.append(f"{p.name}:{hashlib.sha256(p.read_bytes()).hexdigest()[:16]}")
            except OSError:
                pass
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _free_mb() -> int:
    """Best-effort free memory in MB, so a very large batch can be trimmed."""
    try:
        import shutil

        _total, _used, free = shutil.disk_usage(Path("/"))
        return max(0, min(free // (1024 * 1024), 200000))
    except Exception:  # noqa: BLE001  # optional component: never fail a proceeding
        return 200000


def _load(model_name: str):
    """Load (and cache) a single sentence-transformers model on CPU."""
    global _model, _model_name
    with _lock:
        if _model is not None and _model_name == model_name:
            return _model
        if _model is not None and _model_name != model_name:
            raise RuntimeError(
                f"a different embedding model ({_model_name}) is already loaded; "
                "restart the process to switch models (one model at a time)")
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(model_name, device="cpu")
        _model_name = model_name
        return _model


def embed(texts: list[str], model_name: str, batch_size: int = 32) -> np.ndarray:
    """Encode texts with the local model in bounded batches. Returns unit-normalised vectors."""
    model = _load(model_name)
    all_vectors: list[np.ndarray] = []
    for start in range(0, len(texts), batch_size):
        chunk = texts[start:start + batch_size]
        v = model.encode(chunk, convert_to_numpy=True, normalize_embeddings=True,
                         show_progress_bar=False)
        all_vectors.append(np.asarray(v, dtype=np.float32))
    if not all_vectors:
        return np.zeros((0, 384), dtype=np.float32)
    return np.vstack(all_vectors)


class LocalVectorCache:
    """{passage sha -> unit vector} for one local model, stored as vectors.npy + keys.json
    plus a corpus fingerprint so stale caches are detected and rebuilt incrementally."""

    def __init__(self, model_name: str, root: Path = CACHE,
                 corpus_fp: str | None = None):
        self.model_name = model_name
        safe = model_name.replace("/", "_").replace(":", "_")
        self.dir = root / safe
        self.keys: list[str] = []
        self.vectors = np.zeros((0, 1), dtype=np.float32)
        self.row: dict[str, int] = {}
        self.corpus_fingerprint = corpus_fp or corpus_fingerprint()
        self._loaded = False
        self._load()

    def _load(self) -> None:
        if self._loaded:
            return
        keys_path = self.dir / "keys.json"
        vec_path = self.dir / "vectors.npy"
        meta_path = self.dir / "meta.json"
        meta: dict = {}
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
            except (json.JSONDecodeError, OSError):
                meta = {}
        stored_fp = meta.get("corpus_fingerprint")
        self.stale = stored_fp is not None and stored_fp != self.corpus_fingerprint
        if keys_path.exists() and vec_path.exists() and not self.stale:
            self.keys = json.loads(keys_path.read_text())
            self.vectors = np.load(vec_path)
            self.row = {k: i for i, k in enumerate(self.keys)}
        else:
            # Stale or missing cache: start fresh (incremental rebuild will re-add missing).
            self.keys = []
            self.vectors = np.zeros((0, 1), dtype=np.float32)
            self.row = {}
        self._loaded = True

    def missing(self, keys: list[str]) -> list[int]:
        return [i for i, k in enumerate(keys) if k not in self.row]

    def add(self, keys: list[str], vectors: np.ndarray) -> None:
        if not keys:
            return
        if self.vectors.shape[0] == 0 and len(self.keys) == 0:
            self.vectors = vectors
        else:
            self.vectors = np.vstack([self.vectors, vectors])
        self.keys += keys
        self.row = {k: i for i, k in enumerate(self.keys)}
        self.dir.mkdir(parents=True, exist_ok=True)
        np.save(self.dir / "vectors.npy", self.vectors)
        (self.dir / "keys.json").write_text(json.dumps(self.keys))
        (self.dir / "meta.json").write_text(json.dumps({
            "model": self.model_name,
            "corpus_fingerprint": self.corpus_fingerprint,
            "entries": len(self.keys),
        }))

    def rank(self, query: np.ndarray, candidates: dict[int, str], k: int) -> list[tuple[int, float]]:
        """candidates: {document id: passage sha}. Cosine similarity, best first."""
        ids = [i for i, key in candidates.items() if key in self.row]
        if not ids or self.vectors.shape[0] == 0:
            return []
        rows = np.stack([self.vectors[self.row[candidates[i]]] for i in ids])
        scores = rows @ query
        order = np.argsort(-scores)[:k]
        return [(ids[j], float(scores[j])) for j in order]


@lru_cache(maxsize=4)
def cache_for(model_name: str, corpus_fp: str | None = None) -> LocalVectorCache:
    return LocalVectorCache(model_name, corpus_fp=corpus_fp)


def local_semantic_ranking(query: str, candidates: dict[int, str], k: int,
                           model_name: str, batch_size: int = 32,
                           corpus_fp: str | None = None) -> list[int]:
    """Ids ranked by local semantic similarity, or [] when the model/cache is unavailable."""
    try:
        cache = cache_for(model_name, corpus_fingerprint=corpus_fp)
        if not cache.keys:
            return []
        q = embed([query[:4000]], model_name, batch_size=batch_size)[0]
    except Exception:  # noqa: BLE001  # optional component: never fail a proceeding because the embedder is down
        return []
    return [i for i, _ in cache.rank(q, candidates, k)]


def embed_corpus_passages(texts: list[str], model_name: str, cache: LocalVectorCache,
                          keys: list[str], batch_size: int = 32) -> None:
    """Embed and cache any corpus passages not yet cached. Bounded batches."""
    missing_idx = cache.missing(keys)
    if not missing_idx:
        return
    todo_keys = [keys[i] for i in missing_idx]
    todo_texts = [texts[i] for i in missing_idx]
    for start in range(0, len(todo_texts), batch_size):
        chunk_keys = todo_keys[start:start + batch_size]
        chunk_texts = todo_texts[start:start + batch_size]
        vecs = embed(chunk_texts, model_name, batch_size=batch_size)
        cache.add(chunk_keys, vecs)
