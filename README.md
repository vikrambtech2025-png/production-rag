# Production RAG

[![CI](https://github.com/vikrambtech2025-png/production-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/vikrambtech2025-png/production-rag/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![Ruff](https://img.shields.io/badge/lint-ruff-d7ff64.svg)](https://docs.astral.sh/ruff/)

An event-driven, production-grade **Retrieval-Augmented Generation (RAG)** service for PDF ingestion and question answering. Built with FastAPI, Inngest (durable workflows, retries, throttling, rate limiting, AI step tracing), Qdrant (vector store), OpenAI embeddings + chat completions, LlamaIndex PDF parsing/chunking, and a Streamlit frontend.

Implementation of Tech With Tim's [*How to Build a Production-Ready RAG AI Agent in Python (Step-by-Step)*](https://www.youtube.com/watch?v=AUQJ9eeP-Ls), based on the [official tutorial repository](https://github.com/techwithtim/ProductionGradeRAGPythonApp).

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] -->|rag/ingest_pdf| INN[Inngest Dev / Cloud]
    UI -->|rag/query_pdf_ai| INN
    INN <-->|/api/inngest| API[FastAPI service]
    API -->|load-and-chunk| LI[LlamaIndex PDFReader + SentenceSplitter]
    API -->|embed-and-upsert / embed-and-search| OAI[OpenAI text-embedding-3-large · 3072d]
    API -->|upsert / search| QD[(Qdrant · docs)]
    INN -->|llm-answer| LLM[OpenAI gpt-4o-mini]
```

### Workflows

| Workflow | Trigger | Steps | Controls |
| --- | --- | --- | --- |
| `RAG: Ingest PDF` | `rag/ingest_pdf` | `load-and-chunk` → `embed-and-upsert` | Throttle 2 / min; rate limit 1 event / 4 h per `source_id` |
| `RAG: Query PDF` | `rag/query_pdf_ai` | `embed-and-search` → `llm-answer` | Inngest retries + AI observability |

Deterministic point IDs (`uuid5(source_id:chunk_index)`) make re-ingestion idempotent. Each point stores `{"source", "text"}` payload so answers can cite their source files.

## Project layout

```text
main.py            FastAPI app + Inngest workflows (ingest / query)
data_loader.py     LlamaIndex PDF loading, chunking, OpenAI embeddings
vector_db.py       Qdrant collection setup, upsert, similarity search
custom_types.py    Pydantic contracts between Inngest steps
streamlit_app.py   PDF upload + question answering UI, polls Inngest runs
tests/             Offline unit tests (no API keys or services needed)
docker-compose.yml Local Qdrant service
Makefile           Common dev commands
.github/workflows/ CI: ruff lint/format, compile, pytest
```

## Quickstart

Requirements: **Python 3.13**, [uv](https://docs.astral.sh/uv/), Node.js (for `npx`), Docker (or a Qdrant instance on `:6333`), and an OpenAI API key.

```bash
cp .env.example .env          # set OPENAI_API_KEY
uv sync --all-groups

# Terminal 1 — vector database
docker compose up -d qdrant

# Terminal 2 — FastAPI + Inngest SDK endpoint (http://127.0.0.1:8000/api/inngest)
uv run uvicorn main:app --reload

# Terminal 3 — Inngest dev server (dashboard: http://127.0.0.1:8288)
npx --yes inngest-cli@latest dev -u http://127.0.0.1:8000/api/inngest

# Terminal 4 — Streamlit UI (http://localhost:8501)
uv run streamlit run streamlit_app.py
```

On Windows without Docker, Qdrant can also be run directly from the [official Windows release](https://github.com/qdrant/qdrant/releases).

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | — | **Required.** Embeddings (`text-embedding-3-large`) and chat (`gpt-4o-mini`) |
| `QDRANT_URL` | `http://localhost:6333` | Qdrant HTTP endpoint |
| `INNGEST_API_BASE` | `http://127.0.0.1:8288/v1` | Local Inngest event/run API used by Streamlit |

`.env` is git-ignored; never commit credentials.

## Development

```bash
make install     # uv sync --all-groups
make check       # ruff lint + format check + pytest
make format      # auto-fix lint and formatting
```

`uv run pytest` runs fully offline with mocked OpenAI/Qdrant clients.

## Production notes

- **Secrets & access**: move `OPENAI_API_KEY` to a secret manager; put authentication/authorization in front of the FastAPI and Streamlit surfaces before exposing them.
- **Inngest**: set `is_production=True`, configure `INNGEST_EVENT_KEY` / `INNGEST_SIGNING_KEY`, and use the deployed app URL as the sync endpoint.
- **Qdrant**: use managed Qdrant Cloud or a persistent volume, match `qdrant-client` and server minor versions, and add payload indexes / quantization as corpus size grows.
- **Rate limiting**: `rag/ingest_pdf` allows 1 ingestion per 4 hours per `source_id` (intentionally strict in the tutorial). Raise or key this on tenant/user in real deployments.
- **Retrieval quality**: tune `chunk_size=1000`, `chunk_overlap=200`, and `top_k`; add hybrid search, reranking, and groundedness/citation evaluation for production SLAs.

## Attribution & deviations

Core application logic follows the video's official repo. Engineering additions here: explicit `requests` dependency, `QDRANT_URL` env support, `ruff`-formatted sources, `inngest.Throttle(limit=2, ...)` (renamed from `count=` in `inngest>=0.5.6`), offline unit tests, CI, Docker Compose, Makefile, and this documentation.
