from __future__ import annotations

import pytest

from app.ingestion import parse_file_bytes


def test_parse_text_file():
    document = parse_file_bytes("notes.md", b"# Title\n\nAuthentication uses a token.\n")

    assert document.filename == "notes.md"
    assert document.file_type == "md"
    assert "Authentication uses a token." in document.text


def test_rejects_unsupported_file_type():
    with pytest.raises(ValueError, match="Unsupported file type"):
        parse_file_bytes("diagram.png", b"png-bytes")
