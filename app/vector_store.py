from __future__ import annotations

import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.schemas import ChunkRecord, DocumentInfo

try:
    import chromadb
except ImportError:  # pragma: no cover - optional dependency at runtime.
    chromadb = None


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
    right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
    return dot / (left_norm * right_norm)


class JSONVectorStore:
    def __init__(self, persist_directory: str, collection_name: str) -> None:
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.file_path = self.persist_directory / f"{collection_name}.json"
        if not self.file_path.exists():
            self._write_records([])

    def add_chunks(self, chunks: list[ChunkRecord]) -> None:
        existing = {record["id"]: record for record in self._read_records()}
        for chunk in chunks:
            existing[chunk.id] = chunk.model_dump()
        self._write_records(list(existing.values()))

    def query(self, query_embedding: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        records = self._read_records()
        ranked = sorted(
            records,
            key=lambda item: _cosine_similarity(query_embedding, item.get("embedding") or []),
            reverse=True,
        )
        return ranked[:top_k]

    def list_documents(self) -> list[DocumentInfo]:
        records = self._read_records()
        counts: Counter[tuple[str, str | None]] = Counter(
            (record["metadata"]["source_filename"], record["metadata"].get("file_type"))
            for record in records
        )
        return [
            DocumentInfo(filename=filename, chunk_count=count, file_type=file_type)
            for (filename, file_type), count in sorted(counts.items())
        ]

    def delete_collection(self) -> int:
        existing = self._read_records()
        self._write_records([])
        return len({record["metadata"]["source_filename"] for record in existing})

    def get_chunks_by_filename(self, filename: str) -> list[dict[str, Any]]:
        return [
            record
            for record in self._read_records()
            if record["metadata"]["source_filename"] == filename
        ]

    def _read_records(self) -> list[dict[str, Any]]:
        return json.loads(self.file_path.read_text(encoding="utf-8"))

    def _write_records(self, records: list[dict[str, Any]]) -> None:
        self.file_path.write_text(json.dumps(records, indent=2), encoding="utf-8")


class ChromaVectorStore:
    def __init__(self, persist_directory: str, collection_name: str) -> None:
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add_chunks(self, chunks: list[ChunkRecord]) -> None:
        self.collection.upsert(
            ids=[chunk.id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            metadatas=[chunk.metadata for chunk in chunks],
            embeddings=[chunk.embedding for chunk in chunks],
        )

    def query(self, query_embedding: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        ids = result.get("ids", [[]])[0]
        return [
            {"id": chunk_id, "text": text, "metadata": metadata}
            for chunk_id, text, metadata in zip(ids, documents, metadatas)
        ]

    def list_documents(self) -> list[DocumentInfo]:
        result = self.collection.get(include=["metadatas"])
        metadatas = result.get("metadatas", [])
        counts: Counter[tuple[str, str | None]] = Counter(
            (metadata["source_filename"], metadata.get("file_type"))
            for metadata in metadatas
        )
        return [
            DocumentInfo(filename=filename, chunk_count=count, file_type=file_type)
            for (filename, file_type), count in sorted(counts.items())
        ]

    def delete_collection(self) -> int:
        result = self.collection.get(include=["metadatas"])
        deleted_documents = len(
            {metadata["source_filename"] for metadata in result.get("metadatas", [])}
        )
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(name=self.collection_name)
        return deleted_documents

    def get_chunks_by_filename(self, filename: str) -> list[dict[str, Any]]:
        result = self.collection.get(where={"source_filename": filename}, include=["documents", "metadatas"])
        return [
            {"id": chunk_id, "text": text, "metadata": metadata}
            for chunk_id, text, metadata in zip(
                result.get("ids", []),
                result.get("documents", []),
                result.get("metadatas", []),
            )
        ]


@lru_cache(maxsize=1)
def get_vector_store() -> JSONVectorStore | ChromaVectorStore:
    settings = get_settings()
    if settings.vector_store_backend == "json":
        return JSONVectorStore(
            persist_directory=settings.chroma_persist_directory,
            collection_name=settings.collection_name,
        )

    if chromadb is not None:
        try:
            return ChromaVectorStore(
                persist_directory=settings.chroma_persist_directory,
                collection_name=settings.collection_name,
            )
        except Exception:
            pass
    return JSONVectorStore(
        persist_directory=settings.chroma_persist_directory,
        collection_name=settings.collection_name,
    )


def reset_vector_store() -> None:
    get_vector_store.cache_clear()
