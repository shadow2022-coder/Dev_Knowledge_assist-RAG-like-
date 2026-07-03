from __future__ import annotations

from app.citation_validator import validate_citations


def test_validate_citations_accepts_known_chunk_ids():
    result = validate_citations(
        "Authentication returns a token. [source: auth.py::chunk_0]",
        ["auth.py::chunk_0"],
    )

    assert result.valid is True
    assert result.invalid_citations == []


def test_validate_citations_rejects_unknown_chunk_ids():
    result = validate_citations(
        "Authentication returns a token. [source: fake.py::chunk_9]",
        ["auth.py::chunk_0"],
    )

    assert result.valid is False
    assert result.invalid_citations == ["fake.py::chunk_9"]
