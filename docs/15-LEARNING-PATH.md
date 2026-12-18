# 15. Learning Path (Basic -> Advanced) tied to project phases

Each level: concepts -> build in project -> experiment -> self-check questions. Keep a learning journal (docs/learning/journal.md).

## Level 1: Foundations (Phase 0-1)
Concepts: HTTP/REST, async Python, FastAPI DI, Pydantic, SQL basics, Postgres, migrations, JWT, password hashing, Docker.
Build: skeleton, auth, threads. Experiments: measure sync vs async endpoint under load; break RLS on purpose and observe leak.
Self-check: Why UUIDv7? Why RLS vs WHERE clauses? Why refresh-token rotation?

## Level 2: LLM basics (Phase 2)
Concepts: tokens, context window, temperature/top-p, system/user/assistant roles, streaming (SSE), function calling, structured output, costs, rate limits, retries.
Build: provider abstraction, raw chat loop, SSE.
Experiments: same prompt across providers; effect of temperature; count tokens vs cost.
Self-check: What is a token? How does SSE differ from WebSocket? Why circuit breakers?

## Level 3: RAG fundamentals (Phase 3-4)
Concepts: embeddings (cosine), chunking, vector search, ANN/HNSW, BM25, hybrid, reranking, evaluation.
Build: ingestion + vector stores + retrievers + eval harness.
Experiments: labs L1-L7 in docs/07. Record results table.
Self-check: Why does chunk size change recall? When does BM25 beat dense? What do ef_search and m do?

## Level 4: Agents (Phase 5)
Concepts: tool calling, ReAct, planning, graph state, checkpoints, HITL, multi-agent, tracing, evals.
Build: LangGraph graphs; tool framework; LangSmith.
Self-check: What is a reducer? Why checkpoint? When is multi-agent worse than single agent?

## Level 5: Memory & context (Phase 6)
Concepts: short vs long-term memory, summarisation, importance/recency scoring, token budgets, overflow policies, prompt caching.
Build: memory manager, overflow simulator.
Self-check: Why summary-buffer? How do you prevent memory poisoning?

## Level 6: Security & privacy (Phase 7)
Concepts: OWASP LLM Top 10, prompt injection (direct/indirect), PII, tokenisation, DLP, least privilege.
Build: guardrail pipeline + red-team suite.
Self-check: Why mask before embedding? How can tool output attack the agent?

## Level 7: Tools, MCP, data engineering (Phase 8)
Concepts: MCP architecture, sandboxing, text-to-SQL safety, query optimisation, CDC/outbox, event-driven design.
Build: 3 MCP servers, SQL agent, CDC pipeline.
Self-check: outbox vs Debezium? Why read-only role plus AST validation?

## Level 8: Scale & production (Phase 9-10)
Concepts: capacity planning, caching, queues, backpressure, partitioning, replicas, k8s, SLOs, chaos, cost control.
Build: load tests, dashboards, k8s deploy.
Self-check: What breaks first at 10x? How do you roll back a migration safely?

## Glossary (short)
**RAG** retrieve context then generate. **Embedding** vector capturing meaning. **ANN** approximate nearest neighbour search. **HNSW** layered graph index. **IVF** cluster-based index. **RRF** rank fusion by reciprocal rank. **MMR** relevance+diversity re-selection. **HyDE** embed a hypothetical answer. **Reranker** model scoring (query, passage) pairs jointly. **Checkpointer** persists graph state per step. **MCP** protocol for tools/resources. **CDC** streaming data changes. **RLS** DB-enforced row isolation. **SSE** server-to-client event stream over HTTP. **TTFT** time to first token. **PII** personal data. **DLP** data loss prevention. **Tenant** customer organisation.

## Suggested weekly rhythm
Mon plan + read doc; Tue-Thu implement with agent; Fri experiments + write learning doc + benchmark; weekend review/refactor. Always read the agent's code and ask it "explain why" on anything unclear.

## Reading list (verify current versions)
FastAPI/SQLAlchemy/Alembic docs; pgvector README; Qdrant docs; LangGraph docs (persistence, HITL, multi-agent); LangSmith evals guide; Ragas docs; MTEB leaderboard; "Anthropic Contextual Retrieval" post; OWASP LLM Top 10; MCP spec; Designing Data-Intensive Applications (Kleppmann); Google SRE book.
