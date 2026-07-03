.PHONY: help install test api ui run clean

PYTHON := .venv/bin/python
PIP := .venv/bin/pip
PYTEST := .venv/bin/pytest
UVICORN := .venv/bin/uvicorn
STREAMLIT := .venv/bin/streamlit

help:
	@echo "Available targets:"
	@echo "  make install  - install project dependencies into .venv"
	@echo "  make test     - run the pytest suite"
	@echo "  make api      - start the FastAPI backend on port 8000"
	@echo "  make ui       - start the Streamlit frontend on port 8501"
	@echo "  make run      - print the two commands needed for local startup"
	@echo "  make clean    - remove Python cache files"

install:
	$(PIP) install -r requirements.txt

test:
	$(PYTEST) -q

api:
	$(UVICORN) app.main:app --reload

ui:
	$(STREAMLIT) run ui/streamlit_app.py

run:
	@echo "Terminal 1: make api"
	@echo "Terminal 2: make ui"

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
