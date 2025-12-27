"""Simple RAG utility using TF-IDF vectorization for local prototypes.

Provides a DocumentStore that supports adding documents (and simple chunking),
and searching for similar passages with cosine similarity.

This is intentionally lightweight so it works offline for a quick MVP.
"""
from __future__ import annotations

from typing import Dict, List, Tuple
from dataclasses import dataclass, field
import threading

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from typing import Optional

try:
    import faiss
    _has_faiss = True
except Exception:
    faiss = None  # type: ignore
    _has_faiss = False

from sklearn.neighbors import NearestNeighbors


@dataclass
class Passage:
    doc_id: str
    text: str
    meta: Dict = field(default_factory=dict)


class DocumentStore:
    def __init__(self):
        self.lock = threading.Lock()
        self.passages: List[Passage] = []
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.matrix = None

    def _recompute(self):
        texts = [p.text for p in self.passages]
        if texts:
            self.matrix = self.vectorizer.fit_transform(texts)
        else:
            self.matrix = None

    def add_document(self, doc_id: str, text: str, meta: Dict = None, chunk_size: int = 800):
        meta = meta or {}
        # naive chunking by characters to keep it simple
        chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
        with self.lock:
            for c in chunks:
                self.passages.append(Passage(doc_id=doc_id, text=c, meta=meta))
            self._recompute()

    def search(self, query: str, k: int = 5) -> List[Tuple[Passage, float]]:
        with self.lock:
            if self.matrix is None or not self.passages:
                return []
            qv = self.vectorizer.transform([query])
            sims = cosine_similarity(qv, self.matrix)[0]
            idx = np.argsort(-sims)[:k]
            results = []
            for i in idx:
                if sims[i] <= 0:
                    continue
                results.append((self.passages[i], float(sims[i])))
            return results


class EmbeddingIndex:
    """Embedding-based index using FAISS if available, else sklearn NN fallback."""
    def __init__(self, dim: Optional[int] = None):
        self.dim = dim
        self.ids: List[str] = []
        self.vectors = None
        self.lock = threading.Lock()
        self.nn = None
        self.index = None

    def add(self, vectors: np.ndarray, ids: List[str]):
        """Add vectors (2D numpy array) and string ids."""
        with self.lock:
            if self.vectors is None:
                self.vectors = vectors.copy()
                self.ids = ids.copy()
            else:
                self.vectors = np.vstack([self.vectors, vectors])
                self.ids.extend(ids)

            self.dim = self.vectors.shape[1]
            if _has_faiss:
                # build faiss index (inner product on normalized vectors)
                self.index = faiss.IndexFlatIP(self.dim)
                # normalize
                norms = np.linalg.norm(self.vectors, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                vecs = (self.vectors / norms).astype('float32')
                self.index.add(vecs)
            else:
                # sklearn NN with cosine similarity
                self.nn = NearestNeighbors(n_neighbors=min(10, len(self.ids)), metric='cosine')
                self.nn.fit(self.vectors)

    def save(self, path: str):
        """Persist index and ids to disk. If FAISS is available, write FAISS index.
        Otherwise, pickle vectors and ids."""
        import json, pickle, os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        meta = {'ids': self.ids, 'dim': self.dim}
        with open(f"{path}.meta.json", 'w', encoding='utf-8') as f:
            json.dump(meta, f)
        if _has_faiss and self.index is not None:
            faiss.write_index(self.index, f"{path}.faiss")
            # also save raw vectors for rebuilding
            with open(f"{path}.vecs.pkl", 'wb') as f:
                pickle.dump(self.vectors, f)
        else:
            with open(f"{path}.np.pkl", 'wb') as f:
                pickle.dump({'vectors': self.vectors, 'ids': self.ids}, f)

    def load(self, path: str):
        """Load index and ids from disk if present."""
        import json, pickle, os
        meta_path = f"{path}.meta.json"
        if not os.path.exists(meta_path):
            return False
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = json.load(f)
        self.ids = meta.get('ids', [])
        self.dim = meta.get('dim')
        if _has_faiss and os.path.exists(f"{path}.faiss"):
            self.index = faiss.read_index(f"{path}.faiss")
            # load raw vectors if available
            if os.path.exists(f"{path}.vecs.pkl"):
                with open(f"{path}.vecs.pkl", 'rb') as f:
                    self.vectors = pickle.load(f)
            return True
        if os.path.exists(f"{path}.np.pkl"):
            with open(f"{path}.np.pkl", 'rb') as f:
                data = pickle.load(f)
            self.vectors = data.get('vectors')
            self.ids = data.get('ids', [])
            if self.vectors is not None:
                self.nn = NearestNeighbors(n_neighbors=min(10, len(self.ids)), metric='cosine')
                self.nn.fit(self.vectors)
            return True
        return False

    def search(self, qvec: np.ndarray, k: int = 5):
        with self.lock:
            if self.vectors is None:
                return []
            if _has_faiss and self.index is not None:
                # normalize query
                qn = qvec / (np.linalg.norm(qvec) + 1e-12)
                qn = qn.astype('float32')
                D, I = self.index.search(qn.reshape(1, -1), k)
                results = []
                for dist, idx in zip(D[0], I[0]):
                    if idx < 0 or idx >= len(self.ids):
                        continue
                    results.append((self.ids[idx], float(dist)))
                return results
            else:
                dists, idxs = self.nn.kneighbors(qvec.reshape(1, -1), n_neighbors=min(k, len(self.ids)))
                res = []
                for dist, idx in zip(dists[0], idxs[0]):
                    res.append((self.ids[idx], 1.0 - float(dist)))
                return res


# Embedding-capable store wrapper
embedding_index = EmbeddingIndex()


# module-level store
store = DocumentStore()
