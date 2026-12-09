# Replacing Flowise: LEXI (Indian legal chatbot) on LangGraph
 
**Status:** draft for G3 review | **Scope:** first migration only (the production LEXI chatflow)
 
## 1. Target architecture
 
```mermaid
flowchart LR
    LT[LegalTrack app] -->|case_id, message, thread_id| API[FastAPI<br/>API-key auth, SSE streaming]
    API --> G[LangGraph]
    subgraph G[LangGraph]
        R[Intake router<br/>Case Details prefix] --> A[LEXI agent<br/>LLM gateway model]
        A <--> T1[search_legal<br/>Exa, Tavily switchable]
        A <--> T2[fetch_url]
        A <--> T3[get_case_context<br/>LegalTrack API]
    end
    G <--> PG[(Postgres<br/>checkpointer + store)]
    G -.traces.-> TR[LangSmith / Langfuse]
```
 
| Layer | Choice | Replaces in Flowise |
|---|---|---|
| Orchestration | LangGraph agent + intake router | toolAgent_0 |
| Model | LLM gateway model (OpenAI-compatible) | chatGoogleGenerativeAI_0 |
| Short-term memory | Postgres checkpointer, `thread_id` = LegalTrack case + user | bufferMemory_0 (empty sessionId) |
| Long-term / case context | Postgres store, plus live fetch from LegalTrack | "store latest Case Details" prompt rule |
| Tools | Exa (Tavily switchable), URL fetch | exaSearch_0, webBrowser_0 |
| Cache / embeddings | Dropped for v1 (no vector store in the flow) | inMemoryCache_0, googleGenerativeAiEmbeddings_0 |
| API | FastAPI (same choice as p6) | Flowise prediction endpoint |
| Tracing | LangSmith (already wired); Langfuse self-hosted if client data cannot leave | none |
 
## 2. What to migrate first, and why
 
**The LEXI chatflow, the one production flow.** It is a single agent with two tools and no vector store, so it is the smallest real flow. It also forces the shared platform pieces (API, persistence, tracing, auth) that every later flow will reuse. Much of it already exists: gateway client, LEXI prompt, agent graph, search and fetch tools, FastAPI `/chat`.
 
## 3. Effort estimate (remaining work, one developer)
 
| Item | Days |
|---|---|
| Fix Exa call, keep Tavily switch | 0.5 |
| Postgres checkpointer + store, restart-resume test | 1 |
| Auth, call limit, retry and fallback middleware | 1 |
| Tracing and cost/latency logging | 0.5 |
| LegalTrack integration (case context tool, thread mapping) | 2 to 3 (blocked on access) |
| Parity harness and golden set (see 5) | 2 |
| README, API docs, review fixes | 1 |
| **Total** | **8 to 9, range 7 to 12** |