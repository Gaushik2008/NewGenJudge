import numpy as np

from ngj.legal_engine import embeddings
from ngj.legal_engine.search import search_provisions
from ngj.shared.config import get_settings


def test_fusion_deduplicates_and_rewards_agreement():
    fused = embeddings.fuse([1, 2, 3], [3, 4, 1], k=4)
    ids = [i for i, _ in fused]
    assert sorted(ids) == [1, 2, 3, 4] and len(ids) == len(set(ids))
    assert set(ids[:2]) == {1, 3}                     # found by both rankings outrank those found by one


def test_cache_round_trip_and_ranking(tmp_path):
    c = embeddings.VectorCache("fake:model", tmp_path)
    keys = [embeddings.passage_key(t) for t in ("damages for breach", "tenancy deposit", "arbitration clause")]
    assert c.missing(keys) == [0, 1, 2]
    c.add(keys, np.eye(3, dtype=np.float32))
    again = embeddings.VectorCache("fake:model", tmp_path)                  # reloaded from disk
    assert again.missing(keys) == [] and again.missing(["new passage sha"]) == [0]
    ranked = again.rank(np.array([0.1, 0.9, 0.0], dtype=np.float32), {10: keys[0], 20: keys[1], 30: "not cached"}, k=5)
    assert [i for i, _ in ranked] == [20, 10]


def test_search_is_plain_bm25_when_semantic_search_is_off(session):
    assert get_settings().embed_model == ""
    assert embeddings.semantic_ranking("anything", {1: "x"}, 5) == []
    hits = search_provisions(session, "compensation for loss or damage caused by breach of contract", k=5)
    assert ("contract-act-1872", "73") in [(h["act_key"], h["number"]) for h in hits]


def test_an_unreachable_embedder_degrades_to_bm25(session, monkeypatch, tmp_path):
    import httpx
    monkeypatch.setattr(get_settings(), "embed_model", "fake")
    cache = embeddings.VectorCache("fake", tmp_path)
    cache.add(["k"], np.ones((1, 2), dtype=np.float32))
    monkeypatch.setattr(embeddings, "cache_for", lambda model: cache)
    monkeypatch.setattr(embeddings, "embed", lambda texts, client=None: (_ for _ in ()).throw(httpx.ConnectError("down")))
    assert embeddings.semantic_ranking("q", {1: "k"}, 5) == []
    assert search_provisions(session, "period of limitation", ["limitation-act-1963"], k=3)


def test_semantic_ranking_is_fused_into_statute_search(session, monkeypatch):
    from sqlalchemy import select

    from ngj.legal_engine.models import Act, Provision
    target = session.scalar(select(Provision).join(Provision.act).where(Act.key == "contract-act-1872", Provision.number == "56"))
    monkeypatch.setattr(embeddings, "semantic_ranking", lambda q, cands, k: [target.id] if target.id in cands else [])
    hits = search_provisions(session, "compensation for loss or damage caused by breach of contract", ["contract-act-1872"], k=5)
    numbers = [h["number"] for h in hits]
    assert "56" in numbers and "73" in numbers and len(numbers) == len(set(numbers))
