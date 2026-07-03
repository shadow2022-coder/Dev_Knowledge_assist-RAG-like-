# Developer Knowledge Assistant

Developer Knowledge Assistant is a practical internal tool for indexing engineering docs, code files, API notes, and PDFs, then answering questions against that material with source references. It also includes a simple workflow for generating pytest skeletons from indexed Python files.

The goal is straightforward: make onboarding, documentation lookup, and early test planning easier without requiring paid model access to get started.

## Problem It Solves

Engineering teams often have useful knowledge spread across README files, API docs, notes, and source code. Searching manually works up to a point, but it gets slower when the material spans multiple files and formats. This project brings those sources into a single local workflow so developers can upload files, inspect indexed documents, ask source-grounded questions, and turn Python context into starter test cases.

## Features

- Upload `.md`, `.txt`, `.py`, and `.pdf` files from the UI or API.
- Split files into deterministic chunks with chunk metadata.
- Store chunk embeddings in ChromaDB when available, with a JSON fallback for local testing.
- Answer questions using retrieved context and return source references in the response.
- Run citation checking to verify that cited chunk IDs were actually retrieved.
- Generate pytest skeletons from indexed Python files.
- Use mock/local fallbacks when no OpenAI or Anthropic API key is configured.
- Run the backend and UI together through Docker Compose.

## Architecture

```text
+-----------------------+        +----------------------+
|   Streamlit Frontend  | -----> |    FastAPI Backend   |
| upload / ask / tests  |        |  upload / ask / docs |
+-----------------------+        +----------+-----------+
                                            |
                                            v
                                  +---------+----------+
                                  | Ingestion + Chunking|
                                  +---------+----------+
                                            |
                                            v
                                 +----------+-----------+
                                 | Embeddings Provider   |
                                 | sentence-transformers |
                                 | or local hash fallback|
                                 +----------+-----------+
                                            |
                                            v
                                 +----------+-----------+
                                 | Vector Store          |
                                 | ChromaDB or JSON      |
                                 +----------+-----------+
                                            |
                        +-------------------+--------------------+
                        |                                        |
                        v                                        v
               +--------+---------+                    +---------+---------+
               | Source-grounded  |                    | Pytest skeleton   |
               | QA + citation    |                    | generation        |
               | checking         |                    | from code chunks  |
               +------------------+                    +-------------------+
```

## Tech Stack

- Python 3.11+
- FastAPI
- Streamlit
- ChromaDB
- sentence-transformers
- Pydantic
- Pytest
- Docker and Docker Compose

## Backend Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

The health check should be available at [http://localhost:8000/health](http://localhost:8000/health).

If you prefer shorter commands, you can also use:

```bash
make test
make api
make ui
```

## Frontend Setup

Start the backend first, then open a second terminal:

```bash
source .venv/bin/activate
streamlit run ui/streamlit_app.py
```

The UI should be available at [http://localhost:8501](http://localhost:8501).

## Docker Setup

```bash
docker compose up --build
```

This starts:

- FastAPI backend on `http://localhost:8000`
- Streamlit UI on `http://localhost:8501`

## API Examples

Health check:

```bash
curl http://localhost:8000/health
```

Upload a file:

```bash
curl -X POST http://localhost:8000/upload \
  -F "files=@data/sample_docs/auth.py"
```

Ask a question:

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"How does login work?","top_k":5}'
```

Generate tests:

```bash
curl -X POST http://localhost:8000/generate-tests \
  -H "Content-Type: application/json" \
  -d '{"filename":"auth.py","test_framework":"pytest"}'
```

List documents:

```bash
curl http://localhost:8000/documents
```

Clear documents:

```bash
curl -X DELETE http://localhost:8000/documents
```

## UI Demo Flow

1. Start the backend and Streamlit app.
2. Confirm the backend connection status at the top of the page.
3. Upload one or more files and click `Index Files`.
4. Review indexed documents and chunk counts.
5. Ask a question and inspect the returned citations and retrieved context.
6. Select an indexed Python file and generate a pytest skeleton.

## Citation Checking

The app reduces unsupported answers by grounding responses in retrieved chunks and checking whether generated citations match the retrieved sources.

Citation checking is intentionally simple in this version: it extracts `[source: ...]` references from the answer and verifies that each referenced chunk ID exists in the retrieval set returned for that request.

## Test Generation

The test generation flow pulls indexed Python chunks for a selected file, scans for public functions, and produces pytest skeletons with:

- Imports
- Test names
- Arrange / Act / Assert comments
- Edge case placeholders
- Source references as comments

## Testing Instructions

Run the test suite from the project root:

```bash
source .venv/bin/activate
pytest
```

## Limitations

- The local mock answer generator is intentionally lightweight and less fluent than a real LLM.
- PDF extraction quality depends on whether the PDF contains selectable text.
- Test skeleton generation is structural and does not infer real assertions.
- ChromaDB is the intended vector store, but the JSON fallback exists mainly to keep local testing and demos resilient.

## Future Improvements

- Add richer metadata filters for language, module, or document category.
- Improve the fallback answerer with better extractive summaries.
- Support exporting generated tests directly to a file.
- Add background indexing jobs for larger document sets.
- Add stronger PDF parsing for tables and scanned documents.

## Resume Bullets

- Built a FastAPI and Streamlit developer assistant that lets users upload documentation, source code, and PDFs, then ask source-grounded questions through a simple web UI.
- Implemented ChromaDB-based retrieval with deterministic chunk metadata, enabling answers to reference specific source files and chunk IDs.
- Added citation checking to flag unsupported source references in generated answers.
- Built a code-aware test generation workflow that produces pytest skeletons from retrieved Python source context.
- Containerized the backend and frontend with Docker Compose and added pytest coverage for ingestion, chunking, retrieval, and citation validation.

## Interview Talking Points

- Why FastAPI and Streamlit: FastAPI keeps the API layer clean and typed, while Streamlit makes it easy to demonstrate the workflow without building a separate frontend stack.
- Why local fallbacks matter: the project runs without paid keys, which makes local demos and onboarding easier.
- Why citations are useful: the user can inspect where an answer came from instead of treating the response as a black box.
- Why deterministic chunk metadata matters: it keeps retrieval traceable and makes test generation easier to explain.
- Why the test generator is scoped as skeleton generation: it is honest about what the system can infer from source context today.
