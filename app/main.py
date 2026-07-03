from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.chunking import chunk_text
from app.citation_validator import extract_citations, validate_citations
from app.config import get_settings, reload_settings
from app.embeddings import get_embedding_provider, reset_embedding_provider
from app.ingestion import parse_file_bytes
from app.qa_chain import answer_question
from app.retrieval import retrieve_code_chunks, retrieve_relevant_chunks
from app.schemas import (
    AskRequest,
    AskResponse,
    CitationEntry,
    DeleteDocumentsResponse,
    DocumentsResponse,
    GenerateTestsRequest,
    GenerateTestsResponse,
    HealthResponse,
    RetrievedChunk,
    UploadResponse,
    ChunkRecord,
)
from app.test_generator import generate_pytest_skeleton
from app.utils import build_chunk_id, compute_content_hash
from app.vector_store import get_vector_store, reset_vector_store

app = FastAPI(title="Developer Knowledge Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def reset_runtime_state() -> None:
    reload_settings()
    reset_embedding_provider()
    reset_vector_store()


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@app.post("/upload")
async def upload_files(files: list[UploadFile] = File(...)):
    settings = get_settings()
    vector_store = get_vector_store()
    embedding_provider = get_embedding_provider()
    responses: list[UploadResponse] = []

    for upload in files:
        content = await upload.read()
        if len(content) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"{upload.filename} exceeds the max upload size of {settings.max_upload_size_mb} MB",
            )

        try:
            parsed = parse_file_bytes(upload.filename, content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        chunks = chunk_text(
            parsed.text,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        embeddings = embedding_provider.embed_texts(chunks)
        content_hash = compute_content_hash(content)

        records = [
            ChunkRecord(
                id=build_chunk_id(parsed.filename, index),
                text=chunk,
                embedding=embeddings[index],
                metadata={
                    "source_filename": parsed.filename,
                    "chunk_index": index,
                    "chunk_id": build_chunk_id(parsed.filename, index),
                    "file_type": parsed.file_type,
                    "content_hash": content_hash,
                },
            )
            for index, chunk in enumerate(chunks)
        ]
        vector_store.add_chunks(records)
        responses.append(UploadResponse(filename=parsed.filename, chunks_created=len(records)))

    if len(responses) == 1:
        return responses[0]
    return responses


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    vector_store = get_vector_store()
    embedding_provider = get_embedding_provider()
    chunks = retrieve_relevant_chunks(
        question=payload.question,
        top_k=payload.top_k,
        vector_store=vector_store,
        embedding_provider=embedding_provider,
    )
    answer = answer_question(payload.question, chunks)
    chunk_ids = [chunk.chunk_id for chunk in chunks]
    citation_validation = validate_citations(answer, chunk_ids)

    chunks_by_id = {chunk.chunk_id: chunk for chunk in chunks}
    citations = []
    for cited_id in extract_citations(answer):
        chunk = chunks_by_id.get(cited_id)
        if chunk is not None:
            citations.append(
                CitationEntry(
                    chunk_id=chunk.chunk_id,
                    source_filename=chunk.source_filename,
                    chunk_index=chunk.chunk_index,
                )
            )
    retrieved = [
        RetrievedChunk(
            chunk_id=chunk.chunk_id,
            source_filename=chunk.source_filename,
            text_preview=chunk.preview,
        )
        for chunk in chunks
    ]

    return AskResponse(
        answer=answer,
        citations=citations,
        retrieved_chunks=retrieved,
        citation_validation=citation_validation,
    )


@app.post("/generate-tests", response_model=GenerateTestsResponse)
def generate_tests(payload: GenerateTestsRequest) -> GenerateTestsResponse:
    if payload.test_framework.lower() != "pytest":
        raise HTTPException(status_code=400, detail="Only pytest is supported right now")

    vector_store = get_vector_store()
    chunks = retrieve_code_chunks(payload.filename, vector_store)
    if not chunks:
        raise HTTPException(status_code=404, detail="No indexed Python chunks found for that file")

    try:
        test_code, source_chunks_used = generate_pytest_skeleton(payload.filename, chunks)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return GenerateTestsResponse(
        filename=f"test_{payload.filename}",
        test_code=test_code,
        source_chunks_used=source_chunks_used,
    )


@app.get("/documents", response_model=DocumentsResponse)
def list_documents() -> DocumentsResponse:
    vector_store = get_vector_store()
    return DocumentsResponse(documents=vector_store.list_documents())


@app.delete("/documents", response_model=DeleteDocumentsResponse)
def clear_documents() -> DeleteDocumentsResponse:
    vector_store = get_vector_store()
    deleted_documents = vector_store.delete_collection()
    return DeleteDocumentsResponse(status="cleared", deleted_documents=deleted_documents)
