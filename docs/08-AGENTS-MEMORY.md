# 08. Agents, LangChain / LangGraph / LangSmith, Memory & Context Management

## 1. Framework roles
- **LangChain**: component library (model wrappers, splitters, loaders, retrievers, tool decorators). Use components, avoid opaque legacy chains (`LLMChain`, `AgentExecutor`). Use LCEL only for simple pipelines.
- **LangGraph**: runtime for stateful, cyclic agent workflows: nodes (functions), edges (conditional routing), state (TypedDict/Pydantic with reducers), checkpointer (persistence), interrupts (human-in-the-loop), streaming modes (values/updates/messages/custom), subgraphs, Store (cross-thread memory).
- **LangSmith**: tracing every run, datasets, evaluators, prompt hub, online monitoring. Keep behind `Tracer` interface; **Langfuse** as open-source alternative.
Learning ladder: (1) raw provider SDK loop -> (2) LangChain components -> (3) LangGraph graphs -> (4) multi-agent -> (5) evals-driven iteration.

## 2. Agent patterns (implement each as a graph in ai/agents/graphs)
| Pattern | Idea | Use when | Risk |
|---|---|---|---|
| Single-shot RAG | retrieve -> generate | simple Q&A | no recovery |
| Adaptive RAG | router picks path | mixed traffic, cost control | router errors |
| ReAct | think -> act(tool) -> observe loop | tool use, open tasks | loops, cost; cap steps |
| Plan-and-execute | planner makes steps, executor runs, replanner adjusts | long tasks | stale plans |
| Reflection / critic | generate -> critique -> revise | quality-critical writing | 2-3x cost |
| CRAG | grade retrieved docs; if poor, rewrite/search elsewhere | noisy KBs | grader quality |
| Self-RAG | model decides retrieve/critique tokens | research | complexity |
| Supervisor multi-agent | supervisor routes to specialist agents (sql, docs, web) | distinct skill domains | coordination overhead |
| Swarm/handoff | agents transfer control | customer-support flows | tracing difficulty |
| Human-in-the-loop | `interrupt()` before risky tool, resume after approval | writes, payments, deletes | UX latency |
Guards for all: max_steps, token budget, per-tool timeout, tool allow-list per tenant, loop detection, structured tool errors fed back to model.

## 3. State design
```python
class ChatState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]   # reducer appends
    tenant_id: str; user_id: str
    enhanced_query: str | None
    retrieved: list[Chunk]; graded: list[Chunk]
    memories: list[Memory]
    summary: str | None            # rolling summary
    budget: TokenBudget
    steps: int
```
Rules: state is serialisable; no clients in state (inject via config `configurable`); keep large blobs (documents) out of state: store IDs.

## 4. Persistence
`AsyncPostgresSaver` checkpointer (setup creates tables). `thread_id` = our thread UUID; `checkpoint_ns` for subgraphs.
Benefits: resume after crash, time-travel debugging (replay from checkpoint), fork threads, HITL pause/resume.
Housekeeping: prune old checkpoints (retention job). Store (`AsyncPostgresStore`) for cross-thread long-term memory namespaced `(tenant, user, "memories")`.

## 5. Memory architecture
### 5.1 Types
| Memory | Scope | Storage | Example |
|---|---|---|---|
| Working/short-term | within thread | checkpoint messages | last turns |
| Summary | within thread | checkpoint state `summary` | compressed history |
| Entity | thread/user | structured table | "Project X deadline = Jan 5" |
| Semantic (facts/preferences) | cross-thread user | vector store + table | "prefers Python, metric units" |
| Episodic | cross-thread | vector store | past successful solutions |
| Procedural | agent | prompts/skills | learned instructions (admin-curated) |
### 5.2 Short-term strategies (implement all; select by MEMORY_STRATEGY)
1. **Window**: keep last N messages. Simple; loses early facts.
2. **Token trim**: keep newest messages under token budget (`trim_messages`).
3. **Summary**: LLM summarises whole history; replace old messages.
4. **Summary-buffer (recommended default)**: keep last K raw messages + rolling summary of older ones; summarise when buffer > threshold.
5. **Hierarchical summaries**: summary of summaries for very long threads.
6. **Retrieval over history**: embed past messages; fetch relevant ones per turn.
7. **Entity memory**: maintain key facts table updated per turn.
### 5.3 Long-term memory pipeline
1) After a turn, enqueue `extract_memories` job (cheap model; JSON output: facts, preferences, importance 1-5, kind).
2) Dedupe/merge: embed candidate, search existing (cos>0.88) -> update/merge via LLM or skip.
3) Store with embedding, importance, timestamps. 4) **Recall score** = a*similarity + b*recency_decay + c*importance (Generative-Agents style). 5) Inject top 3-8 into system prompt under "User memory". 6) Decay/forget: lower importance on unused; user can view/edit/delete (privacy); respect PII policy before storing; tenant opt-out.
Safety: memories are untrusted text; never let memory content act as instructions (delimit and label them).

## 6. Context window overflow: strategy stack
Define a **TokenBudget** per request: `model_window - reserved_output - safety_margin`, partitioned: system 5%, memory 5-10%, summary 10%, retrieved context 40-50%, recent messages 25-30%, tools/results remainder.
Overflow policy order (cheapest first):
1. Drop low-score retrieved chunks / reduce k. 2. Compress chunks (extractive/LLM contextual compression). 3. Truncate verbose tool outputs (head+tail) and **offload** full outputs to storage with a handle the agent can re-fetch. 4. Trigger summarisation of oldest messages. 5. Reduce memories. 6. Switch to longer-context model. 7. Fail gracefully with message asking to narrow the request.
Also: prompt caching (stable prefix first: system+tools+memory, then variable parts), token counting via tiktoken/provider count API, "lost in the middle" ordering, per-model window registry, sliding summarisation triggers at 70% usage.
Exercise: build 200-turn simulator and graph token usage per strategy vs answer recall.

## 7. Tool calling
Tool = name, description (clear, with examples), Pydantic args schema, async function, timeout, scopes, idempotency, cost class.
Errors return structured text to the model ("ToolError: invalid date; expected YYYY-MM-DD"). Parallel tool calls where safe. Validate args server-side; never trust model-provided tenant ids (take from context).

## 8. Prompting standards
Versioned prompts in `ai/prompts/*.yaml` (id, version, variables, model hints); system prompt sections: role, rules, tools, memory, context with delimiters (`<context>`...`</context>`), output format. Golden prompt tests via evals. Never string-concat user input into system instructions.

## 9. Observability for agents
Trace each node/tool/LLM call with tenant, thread, model, tokens, cost, latency, graph step. Sample 100% in dev, 5-10% prod + all errors. Attach user feedback (thumbs) to trace ids. Datasets from production failures -> regression evals.

## 10. Hands-on labs
A1 raw loop vs LangGraph ReAct same task. A2 add CRAG and compare faithfulness. A3 supervisor with sql+docs agents. A4 HITL approval. A5 kill API mid-run, resume from checkpoint. A6 memory recall experiment. A7 overflow simulator.
