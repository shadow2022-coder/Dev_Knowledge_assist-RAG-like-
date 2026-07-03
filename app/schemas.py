from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "developer-knowledge-assistant"


class UploadResponse(BaseModel):
    filename: str
    chunks_created: int
    status: str = "indexed"


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)


class CitationEntry(BaseModel):
    chunk_id: str
    source_filename: str
    chunk_index: int


class RetrievedChunk(BaseModel):
    chunk_id: str
    source_filename: str
    text_preview: str


class CitationValidationResult(BaseModel):
    valid: bool
    invalid_citations: list[str]


class AskResponse(BaseModel):
    answer: str
    citations: list[CitationEntry]
    retrieved_chunks: list[RetrievedChunk]
    citation_validation: CitationValidationResult


class GenerateTestsRequest(BaseModel):
    filename: str = Field(min_length=1)
    test_framework: str = "pytest"


class GenerateTestsResponse(BaseModel):
    filename: str
    test_code: str
    source_chunks_used: list[str]


class DocumentInfo(BaseModel):
    filename: str
    chunk_count: int
    file_type: str | None = None


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]


class DeleteDocumentsResponse(BaseModel):
    status: str
    deleted_documents: int


class ChunkRecord(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any]
    embedding: list[float] | None = None
