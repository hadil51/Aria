# Aria architecture

## Request path

A client sends `{ thread_id, message }` to `POST /chat/stream`. The API loads the compiled LangGraph app (Postgres checkpointer attached) and runs one turn with that thread id. Events are converted to SSE (`token`, `metadata`, `done`, `error`).

## Graph

```
START
  -> input_filter
       |-- blocked --> output_filter -> END
       |-- ok -------> retrieve -> grade
                                      |-- relevant (+ live?) --> tools -> generate -> output_filter -> END
                                      |-- relevant -----------> generate -> output_filter -> END
                                      |-- empty, rewrites left -> rewrite -> retrieve
                                      |-- empty, cap reached --> generate (decline) -> output_filter -> END
```

### Nodes

- **input_filter** — Presidio anonymizer on the user text; pattern checks for jailbreaks and out-of-scope asks. Redactions events go to `aria_audit_log`.
- **retrieve** — sentence-transformers embedding + Chroma similarity search. Sets `needs_live_info` from simple realtime cues in the query.
- **grade** — structured Mistral call per chunk; only `relevant=true` chunks stay in `graded_docs`.
- **rewrite** — reformulates `query`, increments `rewrite_count`, clears retrieval buffers, loops to retrieve.
- **tools** — MCP web search (or DuckDuckGo fallback) plus a local document lookup helper; results land in `tool_results`.
- **generate** — Mistral stream over grounded context. No graded docs and no tool results produces a fixed decline string. Citations are `{ source, page }` from surviving chunks.
- **output_filter** — Presidio + output moderation, then a `turn_complete` audit record (redactions, tools, sources, decline flag).

## Persistence

LangGraph's Postgres checkpointer stores messages and node state per `thread_id`. Audit rows live in a separate `aria_audit_log` table so chat history and compliance logs do not share a schema.

## Retrieval store

`scripts/ingest_documents.py` (and `POST /documents/ingest`) chunk TXT/MD/PDF files, embed them locally, and upsert into the configured Chroma collection with `source` / `page` metadata used later for citations.

## Observability

On startup, `configure_langsmith()` sets LangSmith / LangChain tracing env vars from settings. Each stream request tags the run with `aria` and the thread id so turns show up as named traces in the LangSmith project.
