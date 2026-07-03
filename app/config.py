from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str
    embedding_provider: str
    llm_provider: str
    vector_store_backend: str
    chroma_persist_directory: str
    collection_name: str
    chunk_size: int
    chunk_overlap: int
    max_upload_size_mb: int
    sentence_transformer_model: str
    openai_api_key: str | None
    anthropic_api_key: str | None
    openai_model: str
    anthropic_model: str

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def persist_path(self) -> Path:
        return Path(self.chroma_persist_directory)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_name="developer-knowledge-assistant",
        embedding_provider=os.getenv("EMBEDDING_PROVIDER", "local").strip().lower(),
        llm_provider=os.getenv("LLM_PROVIDER", "mock").strip().lower(),
        vector_store_backend=os.getenv("VECTOR_STORE_BACKEND", "auto").strip().lower(),
        chroma_persist_directory=os.getenv("CHROMA_PERSIST_DIRECTORY", "data/chroma"),
        collection_name=os.getenv("COLLECTION_NAME", "developer_knowledge"),
        chunk_size=int(os.getenv("CHUNK_SIZE", "900")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "150")),
        max_upload_size_mb=int(os.getenv("MAX_UPLOAD_SIZE_MB", "10")),
        sentence_transformer_model=os.getenv(
            "SENTENCE_TRANSFORMER_MODEL",
            "sentence-transformers/all-MiniLM-L6-v2",
        ),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
    )


def reload_settings() -> Settings:
    get_settings.cache_clear()
    return get_settings()
