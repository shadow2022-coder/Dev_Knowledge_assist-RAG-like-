from __future__ import annotations

import re

from app.config import get_settings
from app.retrieval import RetrievedChunkRecord


NOT_FOUND_MESSAGE = "I could not find this in the indexed sources."


def build_prompt(question: str, chunks: list[RetrievedChunkRecord]) -> str:
    context = "\n\n".join(
        f"Chunk ID: {chunk.chunk_id}\nSource: {chunk.source_filename}\nContent:\n{chunk.text}"
        for chunk in chunks
    )
    return (
        "Answer the question using only the provided context. "
        "If the answer is not supported, say you could not find it in the indexed sources.\n\n"
        f"Question: {question}\n\n"
        f"Context:\n{context}"
    )


def answer_question(question: str, chunks: list[RetrievedChunkRecord]) -> str:
    if not chunks:
        return NOT_FOUND_MESSAGE

    settings = get_settings()
    if settings.llm_provider == "openai" and settings.openai_api_key:
        answer = _openai_answer(question, chunks, settings.openai_api_key, settings.openai_model)
        if answer:
            return answer
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        answer = _anthropic_answer(
            question,
            chunks,
            settings.anthropic_api_key,
            settings.anthropic_model,
        )
        if answer:
            return answer
    return _mock_answer(question, chunks)


def _mock_answer(question: str, chunks: list[RetrievedChunkRecord]) -> str:
    question_terms = {
        token
        for token in re.findall(r"[a-zA-Z_]{3,}", question.lower())
        if token not in {"what", "when", "where", "which", "that", "this", "with", "from", "does"}
    }

    scored: list[tuple[int, RetrievedChunkRecord]] = []
    for chunk in chunks:
        lower_text = chunk.text.lower()
        score = sum(1 for term in question_terms if term in lower_text or term in chunk.source_filename.lower())
        scored.append((score, chunk))

    scored.sort(key=lambda item: (item[0], -item[1].chunk_index), reverse=True)
    best_score = scored[0][0]
    if best_score <= 0:
        return NOT_FOUND_MESSAGE

    best_chunks = [chunk for score, chunk in scored if score == best_score][:2]
    lines = []
    for chunk in best_chunks:
        snippet = _best_snippet(chunk.text, question_terms)
        lines.append(f"{snippet} [source: {chunk.chunk_id}]")
    return "\n".join(lines)


def _best_snippet(text: str, question_terms: set[str]) -> str:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    ranked = []
    for sentence in sentences:
        normalized = sentence.strip()
        if not normalized:
            continue
        score = sum(1 for term in question_terms if term in normalized.lower())
        ranked.append((score, normalized))
    ranked.sort(key=lambda item: (item[0], len(item[1])), reverse=True)
    if ranked and ranked[0][0] > 0:
        return ranked[0][1]
    return text.strip()[:260].rstrip() + ("..." if len(text.strip()) > 260 else "")


def _openai_answer(
    question: str,
    chunks: list[RetrievedChunkRecord],
    api_key: str,
    model: str,
) -> str | None:
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=model,
            input=build_prompt(question, chunks),
        )
        return getattr(response, "output_text", None)
    except Exception:
        return None


def _anthropic_answer(
    question: str,
    chunks: list[RetrievedChunkRecord],
    api_key: str,
    model: str,
) -> str | None:
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model,
            max_tokens=500,
            messages=[{"role": "user", "content": build_prompt(question, chunks)}],
        )
        first_block = response.content[0]
        return getattr(first_block, "text", None)
    except Exception:
        return None
