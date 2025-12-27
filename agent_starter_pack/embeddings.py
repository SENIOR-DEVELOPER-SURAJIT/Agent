"""Embedding provider abstraction.

Supports OpenAI embeddings for MVP. If no provider is configured, raises
an informative error so the caller can fall back to TF-IDF.
"""
from typing import List, Optional
import os

try:
    import openai
except Exception:
    openai = None  # type: ignore


class EmbeddingsError(Exception):
    pass


class EmbeddingsClient:
    def __init__(self, provider: Optional[str] = None):
        # provider: 'openai' or None
        self.provider = provider or os.environ.get('EMBEDDINGS_PROVIDER', 'openai')
        if self.provider == 'openai':
            if openai is None:
                raise EmbeddingsError('openai package not installed')
            key = os.environ.get('OPENAI_API_KEY')
            if not key:
                raise EmbeddingsError('OPENAI_API_KEY not set in environment')
            openai.api_key = key
            # use text-embedding-3-small by default
            self.model = os.environ.get('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
        else:
            raise EmbeddingsError(f'Unsupported embeddings provider: {self.provider}')

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if self.provider == 'openai':
            # OpenAI embeddings API: batching for many texts
            resp = openai.Embedding.create(model=self.model, input=texts)
            return [d['embedding'] for d in resp['data']]
        raise EmbeddingsError('No provider available')
