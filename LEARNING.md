## Learning Log

### Date: 29/10/2026

1. Read [LangSmith documentation](https://docs.langchain.com/langsmith/observability-quickstart) on tracing.
2. Learned how the `@traceable` decorator enables tracing of function execution.
3. Connected LangSmith with the LLM Gateway.
4. Observed how LLM calls are traced in LangSmith.

### Date: 30/10/2026

**ReAct (Reason + Act)**
1. ReAct combines reasoning and action by allowing LLMs to generate thoughts, perform actions, and observe the results in an iterative loop.
2. Reasoning helps to decide what action to take, while observations from actions help improve subsequent reasoning.
3. Unlike a one-time tool call, ReAct follows a continuous Thought → Action → Observation cycle until the task is completed.
4. ReAct addresses the limitations of Chain-of-Thought (CoT), which reasons without interacting with the environment, and action-only methods, which act without explicit reasoning.
5. Thoughts (Reason) help the model to break down complex tasks, plan actions, track progress, handle new information, and adjust its strategy in the next cycle if necessary.
6. Actions allows the model to interact with the external environment, execute tool, query database etc.
7. Observations provide the feedback from the Action step inorder to plan the next steps in the cycle.
8. Though this approach can give factual context and reduce hallucinations, it can still make reasoning errors, can make repetitive steps making in a loop.

**Agents v/s Workflows**
1. Workflows are the system where the LLM and the tooling are orchestrated in a pre-defined order. Here we hardcode the path in which the execution needs to happen.
2. While in Agentic systems, the LLM dynamically decides which tools need to be called, in what order and how many times. For systems where we cannot define an order of execution, we need to rely on agents.
3. There are different type of workflows:
    a. Prompt chaining breaks a task into smaller, fixed steps, where the output of one step becomes the input for the next.
    b. Routing first identifies what type of request has been received and sends it to the most suitable prompt, model, or tool.
    c. Parallelization divides a task into independent parts and processes them simultaneously, or runs the same task multiple times to compare results and improve reliability.
    d. Orchestrator-workers uses a central LLM to understand a complex task, decide what smaller tasks are needed, assign them to different worker LLMs, and combine their results into one final answer.

### Date: 02/11/2026

1. State: It is a collection or record of the conversation, API calls, intermediate results throughout the execution of a task in a conversation. It consists of user's original goal, the current progress of the task execution, tool invoking and the output from them, intermediate analysis etc.
2. Tools: These are the functions, APIs, or other databases which are used to execute or fetch information beyond an LLM's (or Agents) external knowledge.
3. Memory: Memory is the ability of an agent to store, recall and use that information so that the agent can use it for better decision making in the present and future. If memory doesn't exist, every interation with the LLM in an agentic system will be an individual conversation. There are 2 types of memory; short-term and long-term. Short-term memory contains the context of current session which is required only to finish the current task. While long term memory holds the context for much longer period. It generally holds information like generic instructions, user preferences etc which can be useful for many sessions.
4. Control flow: It is a mechanism which decides, at each step, what happens given the current state and who or what decides that; code or model. It is different from workflow, which is having a control over the execution path. But here, we cannot pre-define the execution order, but can limit the boundary for the system to work.
5. Human-in-the-loop: It integrates the human intervention into agentic system for human judgement, approval etc. While agentic system can make decisons and execute functions, certain high-stakes decision like data deletion, money payment, sending out emails require human approval.
6. Multi agents: Systems which involve the collaboration of multiple agents to complete a task or solve a problem. Here the state and memory can be shared between agents in a multi-agent system, but they don't have to be necessarily. It depends on the system architectural design.


### Date: 04/11/2026

# Agent Middleware

| Middleware | Problem it solves | Usage |
|---|---|---|
| **SummarizationMiddleware** | Condenses older conversation history into a semantic summary once message or token counts cross a set limit, while preserving recent messages intact. | Can be used for long running conversations where history is very importatnt. |
| **HumanInTheLoopMiddleware** | It gets the approval or judgemnt of a human before executing or making a risky decision | Anything irreversible: refunds, sending emails to customers, deleting records etc. |
| **ModelCallLimitMiddleware** | It limits the model call per run/thread to avoid repeated looping which also saves time and cost. | Can be used in almost all production agents. |
| **ToolCallLimitMiddleware** | Limits the tool call  which uses an expensive/rate-limited API from being overused. | Paid or rate-limited APIs (web search, geocoding, third-party CRM). |
| **ModelFallbackMiddleware** | If the primary model has an error or is rate-limited or has an outage, it backs up by other models in order. | Fall back from the main model to a second provider or cheaper model. |
| **ToolRetryMiddleware** | Tools fail transiently (timeouts, 5xx, flaky networks). Retries with configurable backoff. | Agents calling internal microservices or external APIs that are occasionally flaky. Use only for idempotent tools. |
| **PIIMiddleware** | It blocks, redacts, mask or hashes sensitive data (emails, card numbers, IPs) that reaches the model, logs, or tools. | Use cases where we are sending user input/information to third party tools or models. |
| **TodoListMiddleware** | On multi-step tasks the agent loses track of the plan. So this middlware write a todo list, plans and tracks progress. | Long, multi-step jobs (report generation, migrations, multi-system onboarding workflows). |
| **LLMToolSelectorMiddleware** | Too many tools confuse the model, waste tokens, and cause wrong tool picks. A cheap LLM pre-selects the relevant tools for each query. | Agents with a large tool catalogue (roughly 15+), such as a platform agent wired to many internal systems. |
| **ContextEditingMiddleware** | Old tool outputs (big search results, DB dumps) bloat the context. It clears stale tool results once a token threshold is crossed. | Tool-heavy agents (research, data lookup, log analysis) where raw outputs are huge and only the latest ones matter. Cheaper than summarizing. |
| **LLMToolEmulator** | You want to test the agent without real tools (cost, side effects, or tools not built yet). An LLM fakes the tool outputs. | Development and CI: prototyping flows before backend APIs exist, or safely testing agents that would otherwise send or delete things. |


### Date: 19/11/2026

## Multi-agent patterns

### Subagents as tools

A main agent has ordinary tools, and some of those tools run a specialist agent internally and return only its final answer. The main agent never gives up control, so all routing passes through it, and each subagent works in its own isolated context. Subagents are stateless between calls and do not talk to the user directly. Use this when the task spans several distinct domains, the specialists need no conversation with the user, and you want centralised control. Example: a main agent that answers "find similar past work for this prospect and draft an outreach email" by calling a research subagent over case studies and proposals, then an email-drafting subagent, with the main agent assembling the result. Why not a swarm: the user should stay in one conversation with one agent, and the specialists do not need to speak to them.

### Supervisor

"Supervisor" is the older name for the same architecture as subagents as tools: a central agent that coordinates workers and keeps control. In current LangChain docs it is not a separate pattern, because the main agent of the subagents pattern is the supervisor. The old `create_supervisor` library, now unmaintained, built the role with handoffs and workers as graph nodes, and the migration replaces that with workers wrapped as tools, so the mechanism is the same. The contrast that matters in practice is with a router, which classifies the input once and dispatches it, whereas a supervisor keeps deciding after each result across turns. Use it when the order of work cannot be fixed in advance and one coordinator should own the decisions. Example: preparing a client proposal pack, where the supervisor calls a research worker first, then, if no relevant case study comes back, chooses to broaden the search or ask the user, otherwise moves on to a drafting worker and then a review worker. Why not a router: a router would dispatch once, whereas this needs a decision after each result.

### Hierarchical teams

A hierarchy is supervisors of supervisors: a middle-tier agent, with its own subagent tools, is wrapped as a tool on the top-level agent. It answers one problem, which is that a single supervisor has too many workers or too much context to choose well, and it costs an extra layer of model calls. Use it only when a flat supervisor is visibly struggling. Example: a top agent for "prepare a full client pack" with a research team agent (case studies, proposals, market information) and a delivery team agent (draft, review, email), each managing its own workers. Why not a flat supervisor: with two or three workers a flat one is simpler and cheaper, and the extra layer buys nothing until the tool list or context becomes unmanageable.

### Network / swarm

In a swarm there is no central controller: each agent has handoff tools to its peers and decides itself when to pass control, with an `active_agent` field in state recording who runs next, so the conversation resumes with the agent that last held it. It gives direct user conversation with whichever specialist is relevant and state that carries across turns, in exchange for predictability and easier debugging, and by default every agent shares the full message history. Use it when the user should converse directly with different specialists as the topic shifts. Example: an internal assistant where a user chats about a client engagement and moves between a case-study agent and a proposal-writing agent, each needing the conversation so far. Why not subagents as tools: the main agent would have to relay everything, and subagents are stateless between turns.

### Custom workflow

A custom workflow is a graph you draw yourself, with fixed edges for the steps you already know and LLM or agent steps only where judgement is needed, so no model decides the order. Use it when the process is known in advance and some steps must always happen, such as an approval, because an edge cannot be skipped the way a prompted step can. Example: the p3 pipeline: retrieve case studies and proposals, grade them, rewrite the query if needed, generate a draft, interrupt for human approval, then send the email. An agent loop can still live inside one node. Why not subagents as tools: an LLM-routed main agent could decide to skip the approval step, while a graph edge guarantees it.


### Date: 07/12/2026
## Flowise chatflow to LangGraph mapping
 
| Flowise component | Flowise config | LangChain / LangGraph replacement | Notes / no clean replacement |
|---|---|---|---|
| Model: `chatGoogleGenerativeAI_0` | `gemini-3-flash-preview` | `ChatGoogleGenerativeAI` (`langchain-google-genai`), or `ChatOpenAI` via the LLM gateway | Preview model name, pin a stable one |
| Embeddings: `googleGenerativeAiEmbeddings_0` | `gemini-embedding-001` | `GoogleGenerativeAIEmbeddings` | Used only by Web Browser, nothing persisted |
| Agent: `toolAgent_0` | Tool Agent; tools: Exa Search, Web Browser; `maxIterations` empty; streaming off; no chat prompt template | `create_react_agent` or `StateGraph` (agent node, `ToolNode`, conditional edge) | Set `recursion_limit` explicitly |
| System prompt | LEXI master prompt in `systemMessage` | Prompt file loaded as `prompt=` | Case-intake rule ("Case Details -" / "Updated Case Details -") should become an `active_case` state field plus a router node |
| Memory: `bufferMemory_0` | Buffer Memory, in-process, `sessionId` empty (taken from request), `memoryKey` = `chat_history` | Checkpointer (`MemorySaver` dev, `PostgresSaver` prod), keyed by `thread_id` | Existing sessions are not portable |
| Cache: `inMemoryCache_0` | In-memory LLM cache | `set_llm_cache(InMemoryCache())` | Per process |
| Tool: `exaSearch_0` | All options empty (defaults) | `ExaSearchResults` (`langchain-exa`) | Same defaults, same results |
| Tool: `webBrowser_0` | Uses chat model + embeddings | Custom `@tool`: fetch, extract text (`trafilatura`, `pypdf`), chunk, embed, top-k | **No maintained equivalent**, build custom |
