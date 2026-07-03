from __future__ import annotations

import re

from app.schemas import CitationValidationResult


CITATION_PATTERN = re.compile(r"\[source:\s*([^\]]+)\]")


def extract_citations(answer: str) -> list[str]:
    return CITATION_PATTERN.findall(answer)


def validate_citations(answer: str, retrieved_chunk_ids: list[str]) -> CitationValidationResult:
    cited_ids = extract_citations(answer)
    known_ids = set(retrieved_chunk_ids)
    invalid = [chunk_id for chunk_id in cited_ids if chunk_id not in known_ids]
    return CitationValidationResult(valid=not invalid, invalid_citations=invalid)
