from __future__ import annotations

import ast
import re
from collections import OrderedDict

from app.retrieval import RetrievedChunkRecord


def generate_pytest_skeleton(filename: str, chunks: list[RetrievedChunkRecord]) -> tuple[str, list[str]]:
    if not chunks:
        raise ValueError("No Python chunks were found for this file")

    module_name = _safe_module_name(filename)
    source_chunks = [chunk.chunk_id for chunk in chunks]
    combined_source = "\n\n".join(chunk.text for chunk in chunks)
    function_names = _extract_function_names(combined_source, chunks)

    lines = ["import pytest", f"import {module_name}", ""]
    if function_names:
        for function_name, source_chunk_id in function_names.items():
            lines.extend(
                [
                    f"# Based on source: {source_chunk_id}",
                    f"def test_{function_name}_happy_path():",
                    "    # Arrange",
                    "    # Act",
                    "    # Assert",
                    "    pass",
                    "",
                    f"def test_{function_name}_edge_case():",
                    "    # Arrange",
                    "    # Act",
                    "    # Assert",
                    "    pass",
                    "",
                ]
            )
    else:
        lines.extend(
            [
                f"# Based on source: {source_chunks[0]}",
                "def test_module_behavior_placeholder():",
                "    # Arrange",
                "    # Act",
                "    # Assert",
                "    pass",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n", source_chunks


def _extract_function_names(
    source: str,
    chunks: list[RetrievedChunkRecord],
) -> OrderedDict[str, str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return OrderedDict()

    mapping: OrderedDict[str, str] = OrderedDict()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            mapping[node.name] = _chunk_for_function(node.name, chunks)
    return mapping


def _chunk_for_function(function_name: str, chunks: list[RetrievedChunkRecord]) -> str:
    marker = f"def {function_name}"
    for chunk in chunks:
        if marker in chunk.text:
            return chunk.chunk_id
    return chunks[0].chunk_id


def _safe_module_name(filename: str) -> str:
    base_name = filename.rsplit(".", 1)[0]
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", base_name)
    if sanitized and sanitized[0].isdigit():
        sanitized = f"module_{sanitized}"
    return sanitized or "module_under_test"
