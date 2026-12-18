# 01. Architecture

## 1. Style
**Modular monolith first** (one FastAPI deployable with strict internal module boundaries) + **separate worker processes**
for heavy/async jobs. Extract to services only when a boundary proves it needs independent scaling.
WHY: a monolith is far easier to learn, debug and agent-develop; strict layering keeps the option to split later.
WHEN to split: ingestion/embedding load, GPU inference, or team size demands independent deploys.

## 2. Logical layers (dependency rule: arrows point inward only)
```
  API (routers, schemas, deps)         <- HTTP/SSE/WebSocket, validation, auth
        |
  Services (use cases)                 <- orchestrates; no HTTP, no SQL
        |
  Domain (entities, interfaces)        <- pure Python; defines Protocols/ABCs
        ^
  Adapters: repositories (SQLAlchemy), vectorstores, llm, embeddings, cache, queue, mcp
        |
  Infrastructure: Postgres, Redis, MinIO, Kafka, LLM APIs
```
Rule: **Domain knows nothing about anyone.** Services depend on domain interfaces. Adapters implement them.
Dependency injection (FastAPI Depends + factory functions) wires adapters at the edge.

## 3. Runtime components
| Component | Role | Scales by |
|---|---|---|
| api (FastAPI/uvicorn+gunicorn) | HTTP, SSE streaming, auth | Replicas behind LB (stateless) |
| worker (Celery/Arq) | ingestion, embedding, summarisation, evals | Queue depth autoscale |
| scheduler | periodic jobs (retention, re-index) | single leader |
| postgres (+pgvector) | OLTP, vectors, checkpoints | PgBouncer, read replicas, partitions |
| redis | cache, rate limit, pub/sub, short memory | cluster/replicas |
| minio/S3 | raw files | managed object store |
| kafka/redpanda (optional) | CDC + event bus | partitions |
| mcp servers | tool providers (fs, sql, custom) | independent processes |
| observability | OTel collector, Prometheus, Grafana, LangSmith | n/a |

## 4. Key flows
### 4.1 Chat request (RAG + agent)
1. Client POST /v1/threads/{id}/messages (stream=true) with JWT.
2. Auth dependency -> tenant context set (`SET LOCAL app.tenant_id`) -> RLS active.
3. Rate-limit + quota check (Redis).
4. Guardrails IN: sanitise, PII mask, injection scan.
5. Load short-term memory (thread state via LangGraph checkpointer) + long-term memories (vector/store search).
6. Query enhancement (condense follow-up, rewrite/multi-query/HyDE depending on router).
7. Retrieval (hybrid -> rerank) from tenant namespace; build context within token budget.
8. LangGraph agent loop: LLM decides tools (MCP/custom) or answers; tool calls pass permission + sandbox checks.
9. Stream tokens via SSE; emit citation events and tool events.
10. Guardrails OUT: validate structure, unmask tokens if reversible policy, moderation check.
11. Persist message, usage metering, trace to LangSmith/OTel; enqueue memory-extraction job.

### 4.2 Ingestion
Upload -> store raw in MinIO -> create `documents` row (status=queued) -> worker: parse (Docling/Unstructured/OCR) ->
sanitise + PII policy -> chunk (strategy per doc type) -> embed (batched, cached, retry) -> upsert vector store ->
update status + counts -> emit event. Idempotent via content hash. Failures go to DLQ with reason.

### 4.3 CDC / sync
Postgres change -> outbox table or Debezium -> Kafka topic -> consumer updates search/vector index or invalidates cache.
(See docs/11.)

## 5. Multi-tenancy model
Shared DB, shared schema, `tenant_id` on every row, **Postgres RLS** enforcing isolation, per-tenant vector
namespace/collection. WHY: cheapest to operate at scale. Upgrade path: dedicated schema/DB for enterprise tenants
(factory chooses connection per tenant).

## 6. Cross-cutting concerns
- **Config**: pydantic-settings, 12-factor env vars, per-env files.
- **Errors**: domain exceptions -> RFC 7807 problem+json handler.
- **Logging**: structlog JSON, correlation id, redaction processor.
- **Tracing**: OpenTelemetry spans across API->service->LLM->DB; LangSmith for LLM runs.
- **Security**: JWT (short-lived) + refresh rotation, RBAC, API keys for service use, audit log.
- **Idempotency**: Idempotency-Key header on POST message/upload.

## 7. Failure handling
Timeouts on every outbound call; retries with exponential backoff+jitter (tenacity); circuit breaker around LLM
providers; provider fallback chain (primary -> secondary -> local); graceful degradation (no rerank -> dense only;
vector DB down -> answer without context + disclaimer flag).

## 8. Architecture Decision Records
Each major choice gets `docs/adr/NNNN-title.md` (Context, Decision, Consequences, Alternatives). Start with:
0001 modular-monolith, 0002 postgres-rls-tenancy, 0003 pgvector-default, 0004 langgraph-orchestration, 0005 sse-streaming.
