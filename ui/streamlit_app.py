from __future__ import annotations

import requests
import streamlit as st


st.set_page_config(page_title="Developer Knowledge Assistant", layout="wide")


def api_url() -> str:
    return st.session_state.get("backend_url", "http://localhost:8000").rstrip("/")


def call_api(method: str, path: str, **kwargs):
    return requests.request(method, f"{api_url()}{path}", timeout=60, **kwargs)


def render_backend_status() -> None:
    try:
        response = call_api("GET", "/health")
        response.raise_for_status()
        st.success("Backend connected.")
    except requests.RequestException:
        st.warning("Backend not reachable. Start the FastAPI server to use indexing and questions.")


def load_documents() -> list[dict]:
    try:
        response = call_api("GET", "/documents")
        response.raise_for_status()
        return response.json().get("documents", [])
    except requests.RequestException:
        return []


st.title("Developer Knowledge Assistant")
st.caption("Upload project files, ask questions, and generate test skeletons from code context.")

with st.sidebar:
    st.header("Settings")
    st.text_input("Backend URL", value="http://localhost:8000", key="backend_url")
    st.info("Use a running FastAPI backend. The default local address is usually correct.")

render_backend_status()

st.divider()
st.subheader("File Upload")
uploads = st.file_uploader(
    "Upload `.md`, `.txt`, `.py`, or `.pdf` files",
    type=["md", "txt", "py", "pdf"],
    accept_multiple_files=True,
)

if st.button("Index Files", use_container_width=True):
    if not uploads:
        st.info("Choose one or more files first.")
    else:
        files_payload = [
            ("files", (upload.name, upload.getvalue(), upload.type or "application/octet-stream"))
            for upload in uploads
        ]
        try:
            response = call_api("POST", "/upload", files=files_payload)
            response.raise_for_status()
            payload = response.json()
            rows = payload if isinstance(payload, list) else [payload]
            for row in rows:
                st.success(f"{row['filename']} indexed with {row['chunks_created']} chunks.")
        except requests.RequestException as exc:
            message = getattr(exc.response, "text", str(exc))
            st.error(f"Indexing failed: {message}")

st.divider()
st.subheader("Indexed Documents")
col1, col2 = st.columns([1, 1])
with col1:
    refresh_docs = st.button("Refresh Documents", use_container_width=True)
with col2:
    clear_enabled = st.checkbox("Confirm clear", value=False)

if st.button("Clear Indexed Documents", type="secondary", use_container_width=True):
    if not clear_enabled:
        st.warning("Confirm clear first.")
    else:
        try:
            response = call_api("DELETE", "/documents")
            response.raise_for_status()
            deleted = response.json().get("deleted_documents", 0)
            st.success(f"Cleared indexed documents. Removed {deleted} document entries.")
        except requests.RequestException as exc:
            message = getattr(exc.response, "text", str(exc))
            st.error(f"Clear failed: {message}")

documents = load_documents()
if not documents:
    st.info("No documents indexed yet.")
else:
    st.dataframe(documents, use_container_width=True, hide_index=True)

st.divider()
st.subheader("Ask Questions")
question = st.text_area("Question", placeholder="How does authentication work?")
top_k = st.slider("Retrieved chunks", min_value=1, max_value=10, value=5)

if st.button("Ask", use_container_width=True):
    if not documents:
        st.info("Upload files first to ask questions.")
    elif not question.strip():
        st.warning("Enter a question first.")
    else:
        try:
            response = call_api("POST", "/ask", json={"question": question, "top_k": top_k})
            response.raise_for_status()
            payload = response.json()
            st.markdown("### Answer")
            st.markdown(
                f"""
                <div style="padding:1rem;border:1px solid #dcdcdc;border-radius:0.75rem;background:#fafafa;">
                    {payload["answer"]}
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("### Citations")
            if payload["citations"]:
                for citation in payload["citations"]:
                    st.code(
                        f"{citation['chunk_id']} ({citation['source_filename']}, chunk {citation['chunk_index']})",
                        language="text",
                    )
            else:
                st.info("No citations were returned for this answer.")

            validation = payload["citation_validation"]
            if validation["valid"]:
                st.success("Citation checking passed.")
            else:
                st.error(f"Invalid citations: {', '.join(validation['invalid_citations'])}")

            with st.expander("Retrieved context"):
                for chunk in payload["retrieved_chunks"]:
                    st.markdown(f"**{chunk['chunk_id']}**")
                    st.write(chunk["text_preview"])
        except requests.RequestException as exc:
            message = getattr(exc.response, "text", str(exc))
            st.error(f"Question failed: {message}")

st.divider()
st.subheader("Test Generation")
python_files = [doc["filename"] for doc in documents if doc.get("file_type") == "py"]
selected_file = st.selectbox(
    "Indexed Python file",
    options=python_files,
    index=None,
    placeholder="Select a Python file",
)

if st.button("Generate Pytest Skeleton", use_container_width=True):
    if not python_files:
        st.info("Upload a Python file before generating tests.")
    elif not selected_file:
        st.warning("Select a Python file first.")
    else:
        try:
            response = call_api(
                "POST",
                "/generate-tests",
                json={"filename": selected_file, "test_framework": "pytest"},
            )
            response.raise_for_status()
            payload = response.json()
            st.code(payload["test_code"], language="python")
            st.caption("Use the code block copy button to copy the generated skeleton.")
            st.write("Source chunks used:")
            for chunk_id in payload["source_chunks_used"]:
                st.code(chunk_id, language="text")
        except requests.RequestException as exc:
            message = getattr(exc.response, "text", str(exc))
            st.error(f"Test generation failed: {message}")
