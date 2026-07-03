from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from app.utils import ensure_supported_file, normalize_whitespace

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - exercised only when dependency is missing.
    PdfReader = None


@dataclass
class ParsedDocument:
    filename: str
    file_type: str
    text: str


def parse_file_bytes(filename: str, content: bytes) -> ParsedDocument:
    extension = ensure_supported_file(filename)

    if extension == ".pdf":
        text = _parse_pdf(content)
    else:
        text = content.decode("utf-8", errors="ignore")

    normalized = normalize_whitespace(text)
    if not normalized:
        raise ValueError(f"{filename} did not contain readable text")

    return ParsedDocument(filename=filename, file_type=extension.lstrip("."), text=normalized)


def _parse_pdf(content: bytes) -> str:
    if PdfReader is None:
        raise ValueError("PDF support requires pypdf to be installed")

    reader = PdfReader(BytesIO(content))
    page_text = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(page_text)
