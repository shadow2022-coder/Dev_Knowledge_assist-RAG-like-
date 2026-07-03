from __future__ import annotations

from dataclasses import dataclass

from app.embeddings import BaseEmbeddingProvider
from app.utils import text_preview


@dataclass
class RetrievedChunkRecord:
    chunk_id: str
    source_filename: str
    chunk_index: int
    text: str
    file_type: str | None = None

    @property
    def preview(self) -> str:
        return text_preview(self.text)


def retrieve_relevant_chunks(
    question: str,
    top_k: int,
    vector_store,
    embedding_provider: BaseEmbeddingProvider,
) -> list[RetrievedChunkRecord]:
    query_embedding = embedding_provider.embed_query(question)
    rows = vector_store.query(query_embedding=query_embedding, top_k=top_k)
    return [_to_record(row) for row in rows]


def retrieve_code_chunks(filename: str, vector_store) -> list[RetrievedChunkRecord]:
    rows = vector_store.get_chunks_by_filename(filename)
    filtered = [row for row in rows if row["metadata"].get("file_type") == "py"]
    return [_to_record(row) for row in filtered]


def _to_record(row: dict) -> RetrievedChunkRecord:
    metadata = row["metadata"]
    return RetrievedChunkRecord(
        chunk_id=row["id"],
        source_filename=metadata["source_filename"],
        chunk_index=int(metadata["chunk_index"]),
        text=row["text"],
        file_type=metadata.get("file_type"),
    )
