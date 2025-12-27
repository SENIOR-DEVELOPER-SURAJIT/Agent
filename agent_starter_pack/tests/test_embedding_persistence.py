import numpy as np
import tempfile
import os

from agent_starter_pack.rag import EmbeddingIndex


def test_save_and_load_roundtrip(tmp_path):
    rng = np.random.RandomState(0)
    vectors = rng.randn(4, 16).astype('float32')
    ids = [f"doc{i}" for i in range(4)]

    idx = EmbeddingIndex(dim=16)
    idx.add(vectors, ids)

    path = str(tmp_path / "embed_test")
    idx.save(path)

    # load into a fresh instance
    new = EmbeddingIndex()
    assert new.load(path) is True
    assert new.ids == ids
    assert new.vectors is not None
    assert new.vectors.shape[0] == 4

    # search for a vector and ensure top match is the same id
    q = vectors[2]
    res = new.search(q, k=1)
    assert len(res) == 1
    assert res[0][0] == ids[2]


def test_load_missing_returns_false(tmp_path):
    new = EmbeddingIndex()
    assert new.load(str(tmp_path / "nope")) is False
