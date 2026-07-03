from __future__ import annotations

from app.qa_chain import NOT_FOUND_MESSAGE, answer_question
from app.retrieval import RetrievedChunkRecord


def test_rag_pipeline_indexes_documents_and_answers_question(client):
    upload_response = client.post(
        "/upload",
        files=[
            (
                "files",
                (
                    "auth.py",
                    b"def login(username, password):\n    '''Login validates a user and returns a token.'''\n    return 'token'\n",
                    "text/x-python",
                ),
            ),
            (
                "files",
                (
                    "api_spec.md",
                    b"POST /login validates a user and returns an access token when the credentials match.\n",
                    "text/markdown",
                ),
            ),
        ],
    )

    assert upload_response.status_code == 200

    ask_response = client.post(
        "/ask",
        json={"question": "How does login validate a user?", "top_k": 3},
    )

    assert ask_response.status_code == 200
    payload = ask_response.json()
    assert payload["answer"] != NOT_FOUND_MESSAGE
    assert payload["citation_validation"]["valid"] is True
    assert payload["retrieved_chunks"]
    assert payload["citations"]


def test_upload_rejects_unsupported_files(client):
    response = client.post(
        "/upload",
        files=[("files", ("diagram.png", b"binary", "image/png"))],
    )

    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_generate_tests_returns_pytest_skeleton(client):
    client.post(
        "/upload",
        files=[
            (
                "files",
                (
                    "auth.py",
                    b"def login(username, password):\n    return 'token'\n\ndef verify_password(password):\n    return True\n",
                    "text/x-python",
                ),
            )
        ],
    )

    response = client.post(
        "/generate-tests",
        json={"filename": "auth.py", "test_framework": "pytest"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["filename"] == "test_auth.py"
    assert "def test_login_happy_path" in payload["test_code"]
    assert "Based on source: auth.py::chunk_0" in payload["test_code"]


def test_mock_llm_fallback_returns_not_found_without_matching_context():
    answer = answer_question(
        "How is billing calculated?",
        [
            RetrievedChunkRecord(
                chunk_id="auth.py::chunk_0",
                source_filename="auth.py",
                chunk_index=0,
                text="This module validates a user and returns an access token.",
                file_type="py",
            )
        ],
    )

    assert answer == NOT_FOUND_MESSAGE
