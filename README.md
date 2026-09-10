# Aria

Aria is a customer support agent that answers only from your company's documents. Every reply is grounded in retrieved chunks with source citations; if the docs do not cover the question, Aria declines instead of guessing.

## Stack

- Backend: FastAPI, LangGraph, LangChain, Mistral AI
- Retrieval: ChromaDB + sentence-transformers (local embeddings)
- Memory: PostgreSQL via LangGraph Postgres checkpointer
- Safety: Microsoft Presidio (PII), basic moderation filters
- Tools: MCP client for web search / live lookup
- Observability: LangSmith
- Frontend: React, Vite, TypeScript, SSE streaming

## Setup

### Prerequisites

- Python 3.11+
- Node 18+
- Docker (for local Postgres) or a reachable Postgres instance
- A Mistral API key

### Environment

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Fill in at least `MISTRAL_API_KEY` and `DATABASE_URL`. Optional: `LANGSMITH_API_KEY`, `MCP_WEB_SEARCH_URL`.

### Local Postgres + backend (docker-compose)

```bash
export MISTRAL_API_KEY=your_key
docker compose up --build
```

Backend listens on `http://localhost:8000`. Compose runs document ingestion on container start.

### Backend without Compose

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python scripts/ingest_documents.py
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. `VITE_API_URL` should point at the backend.

### Re-ingest documents

Place PDF/TXT/MD files under `backend/data/sample_docs` (or your configured `DOCS_SOURCE_DIR`), then:

```bash
cd backend
python scripts/ingest_documents.py
```

Or `POST /documents/ingest` against a running backend.

## How it works

Each chat turn runs through a LangGraph state machine:

1. Input filter — Presidio redacts PII; moderation blocks jailbreak / out-of-scope prompts
2. Retrieve — embed the query and pull top-k chunks from ChromaDB
3. Grade — Mistral scores each chunk for relevance; drop noise
4. Rewrite (optional) — if nothing relevant survives, reformulate and retrieve again (max 2)
5. Tools (optional) — live / real-time questions call MCP web search and document lookup
6. Generate — Mistral answers only from graded context + tool results, with `[source:file:page]` citations, or declines
7. Output filter — PII + moderation on the answer; audit row written to Postgres
8. Checkpoint — thread state saved so refresh / restart restores the conversation

Tokens from the generate node stream to the UI over SSE (`POST /chat/stream`). History comes from `GET /chat/history/{thread_id}`.

## Deploy

- **Backend (Railway):** set root or use `railway.json`; provision Postgres and set `DATABASE_URL`, `MISTRAL_API_KEY`, `ALLOWED_ORIGINS` to your Vercel domain.
- **Frontend (Vercel):** deploy `frontend/`, set `VITE_API_URL` to the Railway public URL.

See `docs/architecture.md` for a short walkthrough of the graph.
