# 00. Project Brief

## 1. Vision
Nexus is a multi-tenant AI chat platform where organisations upload knowledge (PDFs, docs, web pages, databases),
chat with it through retrieval-augmented generation (RAG), and run agents that call tools (search, SQL, files, MCP).
It is built as a **learning lab + production reference**: each capability exists in several variants so you can
compare them with real metrics and understand when each one is the right tool.

## 2. Goals
1. **Learn** the whole stack, basic to advanced, by implementing each approach in code.
2. **Production-grade backend**: secure, observable, tested, horizontally scalable to millions of users.
3. **Agent-buildable**: docs/skills precise enough that a coding agent implements phase by phase with minimal ambiguity.
4. **Swappable everything**: LLM provider, embedding model, vector DB, retriever, memory strategy behind interfaces.

## 3. Non-goals (for now)
- Frontend implementation (placeholder only). - Fine-tuning LLMs. - Mobile apps. - Multi-region active-active.

## 4. Personas
| Persona | Needs |
|---|---|
| End user | Fast streamed answers with citations, persistent threads, remembered preferences |
| Tenant admin | Upload/manage knowledge, see usage, manage members, data controls |
| Platform operator | Observability, cost control, rate limits, safe rollouts |
| Developer (you, learning) | Clear code, comparisons, benchmarks, docs |

## 5. Core capabilities (epics)
E1 Auth and multi-tenancy | E2 Chat threads and streaming | E3 Ingestion pipeline | E4 RAG retrieval suite |
E5 Agents (LangGraph) | E6 Memory (short/long/summary) | E7 Guardrails and privacy | E8 MCP and tools |
E9 Data layer (CDC, query optimisation) | E10 Observability and evals | E11 Scale and deployment | E12 Billing/usage metering.

## 5b. Learning matrix (what you will be able to explain after each epic)
| Epic | You can answer |
|---|---|
| E3/E4 | Why chunk size matters; HNSW vs IVF; hybrid vs dense; when reranking pays off |
| E5/E6 | ReAct vs plan-execute; checkpointers; how to survive context overflow |
| E7 | PII masking vs tokenisation; prompt-injection defence layers |
| E8/E9 | MCP architecture; safe text-to-SQL; CDC vs outbox |
| E11 | Why stateless pods; PgBouncer; partitioning; cache layers; queue backpressure |

## 6. Success metrics
- Retrieval: recall@5 >= 0.85 and MRR tracked on golden dataset; faithfulness >= 0.9 (LLM-judge/Ragas).
- Latency: time-to-first-token p95 < 1.5s (cached) / < 3s (uncached); API non-LLM endpoints p95 < 200ms.
- Reliability: 99.9% API availability target; zero cross-tenant data leaks (tested).
- Cost: per-tenant token metering accurate within 1%.
- Learning: every module has a docs/learning entry + runnable example.

## 7. Assumptions
Python 3.12, PostgreSQL 16, Redis 7, Docker Compose for dev, Linux. LLM provider default configurable
(cloud or local Ollama). Frontend later (React/Next.js) consuming docs/10 API.

## 8. Glossary
RAG, embedding, chunk, ANN, HNSW, IVF, RRF, MMR, HyDE, reranker, checkpointer, MCP, CDC, RLS, SSE, TTFT, PII, DLP, tenant.
(See docs/15 for one-paragraph explanations of each.)
