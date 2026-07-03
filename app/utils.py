from __future__ import annotations

import hashlib
import re
from pathlib import Path


SUPPORTED_EXTENSIONS = {".md", ".txt", ".py", ".pdf"}


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def ensure_supported_file(filename: str) -> str:
    extension = get_file_extension(filename)
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type: {extension or 'unknown'}. Supported: {supported}")
    return extension


def compute_content_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def build_chunk_id(filename: str, chunk_index: int) -> str:
    return f"{filename}::chunk_{chunk_index}"


def text_preview(text: str, limit: int = 220) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."
