from __future__ import annotations

from app.chunking import chunk_text


def test_chunk_text_creates_deterministic_non_empty_chunks():
    text = "Authentication validates the user.\n\n" * 40

    first = chunk_text(text, chunk_size=120, chunk_overlap=20)
    second = chunk_text(text, chunk_size=120, chunk_overlap=20)

    assert first == second
    assert first
    assert all(chunk.strip() for chunk in first)
    assert len(first) > 1
