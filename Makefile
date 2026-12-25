.PHONY: install qdrant api inngest ui lint format test check

install:
	uv sync --all-groups

qdrant:
	docker compose up -d qdrant

api:
	uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000

inngest:
	npx --yes inngest-cli@latest dev -u http://127.0.0.1:8000/api/inngest

ui:
	uv run streamlit run streamlit_app.py

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest

check: lint test
