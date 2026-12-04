# P6: Company-brief agent served as an API

The P4 research team (a coordinator agent that calls researcher, analyst and writer subagents as tools) served over HTTP. This is the shape that replaces a Flowise deployment: an agent behind an API, with persistent threads, streaming, API-key auth, reliability middleware, tracing and a minimal chat page.

```
Chat page ──HTTP + X-API-Key──▶ FastAPI (app.py) ──▶ coordinator ──▶ research_company / analyze_company / write_brief
                                      │                                   │
                                      ├─▶ Postgres (thread state)         └─▶ web_search (Tavily), LLM gateway
                                      └─▶ LangSmith (traces)
```

## What is in the folder

| File | Purpose |
|---|---|
| `app.py` | FastAPI app: endpoints, API-key auth, Postgres checkpointer opened at startup |
| `coordinator.py` | `build_coordinator(checkpointer)` factory, so the server chooses the checkpointer |
| `subagent_tools.py` | Researcher, analyst and writer agents and the tools that wrap them |
| `tools.py` | `web_search` and `save_brief` |
| `model.py`, `prompts.py`, `state.py` | Model setup (timeouts, token cap, fallback models), prompts, shared state |
| `static/index.html` | Minimal streaming chat page |
| `seed_thread.py`, `resume_thread.py` | Scripts that prove thread resume across processes |

## Setup

1. **Postgres.** With Docker:
   ```powershell
   docker run --name p6-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=p6 -p 5432:5432 -d postgres:16
   ```
   A local install also works; create an empty database named `p6`.

2. **`.env`** in the project folder:
   ```
   LLM_GATEWAY_BASE_URL=<OpenAI-compatible gateway URL>
   LLM_GATEWAY_API_KEY=<gateway key>
   TAVILY_API_KEY=<Tavily key>
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/p6?sslmode=disable
   API_KEY=<random string, e.g. python -c "import secrets; print(secrets.token_urlsafe(24))">
   LANGSMITH_TRACING=true
   LANGSMITH_API_KEY=<LangSmith key>
   LANGSMITH_PROJECT=<project name>
   ```

3. **Dependencies** (uv): `fastapi`, `uvicorn`, `langgraph`, `langgraph-checkpoint-postgres`, `psycopg[binary,pool]`, `python-dotenv`, `langchain`, `langchain-openai`, `tavily-python`.

4. **Run the server:**
   ```powershell
   uv run python -m uvicorn app:app --port 8000
   ```

5. Open `http://localhost:8000` for the chat page (enter the API key once), or call the API directly.

## API

Every endpoint except `/health` and `/` requires the header `X-API-Key: <API_KEY>`. A missing or wrong key returns `401`.

| Method and path | Body | Returns |
|---|---|---|
| `POST /threads` | none | `{"thread_id": "t-..."}` |
| `POST /threads/{id}/messages` | `{"message": "..."}` | `{"thread_id", "reply", "brief", "elapsed_s"}` (waits for the full run) |
| `POST /threads/{id}/stream` | `{"message": "..."}` | Server-Sent Events, see below |
| `GET /threads/{id}/history` | none | `{"thread_id", "messages", "company", "brief"}`; `404` for an unknown thread |
| `GET /health` | none | `{"status": "ok"}` |

A thread exists in Postgres from its first message; `POST /threads` only issues an id.

## Tracing

LangSmith tracing is enabled through the environment variables above. A full run shows the coordinator, each tool call and the subagent model calls.

**[Trace](https://smith.langchain.com/public/17900d18-a439-4cac-9310-3d2ba41f6568/r/01a23bcf-074b-74c0-b3a8-fafccae8b87c?start_time=2026-12-03T12%3A09%3A13.291225Z)**

## Demo

[Demo video](video/Demo.mp4)