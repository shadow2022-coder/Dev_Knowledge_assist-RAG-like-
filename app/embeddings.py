from __future__ import annotations

import hashlib
import math
from functools import lru_cache

from app.config import get_settings


class BaseEmbeddingProvider:
    name = "base"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


class HashEmbeddingProvider(BaseEmbeddingProvider):
    name = "hash-fallback"

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = text.lower().split()
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = digest[0] % self.dimensions
            sign = 1.0 if digest[1] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class SentenceTransformerProvider(BaseEmbeddingProvider):
    name = "sentence-transformers"

    def __init__(self, model_name: str, local_files_only: bool = True) -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, local_files_only=local_files_only)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, convert_to_numpy=False).tolist()


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "text-embedding-3-small") -> None:
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]


@lru_cache(maxsize=1)
def get_embedding_provider() -> BaseEmbeddingProvider:
    settings = get_settings()

    if settings.embedding_provider == "hash":
        return HashEmbeddingProvider()

    if settings.embedding_provider == "openai" and settings.openai_api_key:
        try:
            return OpenAIEmbeddingProvider(api_key=settings.openai_api_key)
        except Exception:
            return HashEmbeddingProvider()

    try:
        return SentenceTransformerProvider(
            settings.sentence_transformer_model,
            local_files_only=True,
        )
    except Exception:
        return HashEmbeddingProvider()


def reset_embedding_provider() -> None:
    get_embedding_provider.cache_clear()
