# 05. Execution Plan: Phases, Tasks, Acceptance Criteria

AGENT RULES: do tasks in order. Each task lists FILES, STEPS, LEARNING (what the code comments must teach), ACCEPTANCE.
Stop after each phase, run `make check`, write `docs/learning/<phase>.md`, commit `feat(phase-N): ...`.

---
## PHASE 0: Foundations (week 1)
**T0.1 Repo + tooling.** Create structure from docs/02, pyproject (ruff, mypy strict, pytest, import-linter), pre-commit, Makefile, CI.
ACCEPT: `make check` runs on empty skeleton; CI green.
**T0.2 Docker stack.** docker-compose base (postgres+pgvector, redis, minio), Dockerfile multi-stage, `.env.example`.
ACCEPT: `make up` healthy; psql can `CREATE EXTENSION vector`.
**T0.3 Core.** config.py (Settings, validation), logging.py (structlog JSON + redaction processor), errors.py (RFC7807), middleware (request id, timing), health endpoint (checks db/redis/s3).
LEARNING: comments on 12-factor config, structured logging, why problem+json.
ACCEPT: GET /v1/health JSON; errors return problem+json; logs contain request_id.
**T0.4 DB + Alembic.** Async engine, session factory, base model, first migration (extensions: vector, citext, pg_trgm, uuid helpers).
ACCEPT: migrate up/down works in CI.

## PHASE 1: Auth, tenancy, threads (weeks 2-3)
**T1.1 Models+migrations:** tenants, users, memberships, api_keys, threads, messages (partitioned), audit_log. RLS policies + non-superuser app role.
**T1.2 Auth:** register/login/refresh/logout, Argon2, JWT access+rotating refresh (stored hashed, reuse detection), RBAC dependency `require_role()`.
**T1.3 Tenant context:** dependency that opens a transaction and `SET LOCAL app.tenant_id`.
**T1.4 Threads/messages CRUD** with pagination (cursor), repositories + services + routers.
LEARNING: repository pattern, UoW, RLS explained in comments, JWT pitfalls.
ACCEPT: integration tests with testcontainers; **cross-tenant isolation test** passes (user of tenant A cannot read B via any endpoint); 80% coverage on auth.

## PHASE 2: LLM layer + streaming chat (weeks 3-4)
**T2.1 LLMProvider interface** (`generate`, `stream`, `count_tokens`, `supports_tools`), implementations OpenAI, Anthropic, Ollama; retries (tenacity), timeouts, circuit breaker, fallback chain, cost accounting (usage_events).
**T2.2 Prompt management:** `ai/prompts/` versioned templates (jinja/yaml) + loader; system prompt with variables.
**T2.3 Chat endpoint with SSE:** POST /threads/{id}/messages?stream=true. Events: `token`, `citation`, `tool`, `done`, `error`. Persist assistant message at end; handle client disconnect (cancel generation).
**T2.4 Plain Python loop baseline:** manual conversation loop (no LangChain) to learn raw API.
**T2.5 Redis rate limiting** (sliding window) + token quota per tenant.
ACCEPT: streaming works with curl; provider swap via env only; fallback test with a failing primary; rate limit returns 429 + Retry-After.

## PHASE 3: Ingestion pipeline (weeks 4-6)
**T3.1 Object storage client** (presigned upload), documents/collections tables, upload endpoint, sha256 dedup.
**T3.2 Parsers/loaders:** PDF (Docling), DOCX, HTML (trafilatura), Markdown, TXT, CSV; OCR fallback. Interface `Loader` -> `ParsedDocument(pages, metadata)`.
**T3.3 Chunkers (all, see docs/07):** fixed, recursive, sentence-window, semantic, structure-aware, parent-child. Factory + per-collection config.
**T3.4 Embedders:** OpenAI, local sentence-transformers (BGE/E5), Ollama; batching, retry, embedding cache (hash->vector in Redis/Postgres), Matryoshka truncation option.
**T3.5 Celery tasks:** parse -> chunk -> embed -> upsert; idempotent; progress status; DLQ; retry policy.
**T3.6 Lab:** notebooks/chunking_lab + `scripts/bench_chunking.py`: same corpus, each chunker, report chunk count, avg size, retrieval recall.
ACCEPT: upload PDF -> status ready within SLA; re-upload same file skipped; failed parse sets status=failed with reason.

## PHASE 4: Vector stores + retrieval suite (weeks 6-9)
**T4.1 VectorStore interface:** `upsert`, `delete`, `search(vector, k, filter)`, `hybrid_search?`, `count`, namespaces.
**T4.2 Adapters:** pgvector (HNSW+IVFFlat), Qdrant, then Chroma, FAISS, Weaviate, Milvus (each gated by a contract test suite shared across adapters: same tests must pass for every adapter).
**T4.3 Retrievers:** dense, BM25/FTS, hybrid (RRF), MMR, multi-query, HyDE, parent-document, self-query (metadata filters), contextual retrieval.
**T4.4 Rerankers:** cross-encoder (bge-reranker), Cohere, LLM-listwise.
**T4.5 Query enhancement:** condense, rewrite, step-back, decompose, router/intent (docs/07 section 6).
**T4.6 Context builder:** dedupe, order, token budget packing, citation ids.
**T4.7 Benchmark + eval harness:** golden dataset (50-200 Q/A w/ source chunks), metrics recall@k, MRR, nDCG, latency, cost; `make bench` outputs markdown table to docs/learning/benchmarks.md.
ACCEPT: switching VECTOR_STORE/RETRIEVER by env works; adapter contract tests green for >=3 stores; benchmark table committed.

## PHASE 5: Agents (weeks 9-11)
**T5.1 LangGraph basics:** state schema, RAG graph (retrieve -> grade -> generate), Postgres checkpointer, thread_id mapping.
**T5.2 Patterns:** ReAct tool agent; plan-and-execute; router; supervisor (multi-agent); reflection/critic; CRAG/Self-RAG graph; human-in-the-loop interrupt (approval before risky tool).
**T5.3 Tool framework:** `Tool` interface, registry, JSON-schema args, timeouts, permission scopes, audit log per call.
**T5.4 LangSmith/Langfuse tracing** via tracer interface; run metadata (tenant, thread, model).
**T5.5 Evals:** LangSmith datasets + Ragas (faithfulness, answer relevancy, context precision/recall).
ACCEPT: streaming of graph events to SSE; resume thread after process restart (checkpoint); approval flow works.

## PHASE 6: Memory & context management (weeks 11-12)
**T6.1** Short-term strategies: window (last N), token-trim, summary, summary-buffer, entity memory.
**T6.2** Long-term memory: extraction job (LLM extracts facts/preferences) -> dedupe/merge -> store w/ embeddings + importance + decay; recall by similarity+recency+importance.
**T6.3** Overflow handling pipeline (docs/08 section 5): budgeting, truncation order, summarisation triggers, tool-output offload.
**T6.4** Memory API: list/edit/delete memories (user control, GDPR).
ACCEPT: 200-turn synthetic conversation stays within budget; recall test finds fact from turn 3; user can delete memory and it is gone from vector store.

## PHASE 7: Safety & data protection (weeks 12-13)
**T7.1** Sanitisation pipeline; **T7.2** PII detection+masking/tokenisation vault; **T7.3** injection/jailbreak detection; **T7.4** moderation; **T7.5** output validation; **T7.6** secrets/PII log redaction; **T7.7** policy per tenant (mask|tokenise|block); **T7.8** red-team test suite.
ACCEPT: red-team suite >=95% blocked; no PII in logs (test greps); reversible tokenisation round-trips.

## PHASE 8: MCP, tools, data access, CDC (weeks 13-15)
**T8.1** MCP servers: filesystem (sandboxed), postgres_query (read-only), custom tools. **T8.2** MCP client + registry + per-tenant allow-list.
**T8.3** Text-to-SQL agent w/ schema pruning + sqlglot validation + EXPLAIN cost guard. **T8.4** Outbox pattern + worker. **T8.5** Debezium/Redpanda CDC consumer keeping vector index in sync. **T8.6** Folder-watch ingestion.
ACCEPT: agent answers a DB question safely; destructive SQL rejected; document update in Postgres reaches vector store < 5s via CDC.

## PHASE 9: Scale, performance, reliability (weeks 15-17)
Caching layers (embedding, retrieval, semantic answer cache), PgBouncer, partition maintenance, read replicas routing, queue autoscaling signals, backpressure, load tests (k6) to 1k concurrent streams, profiling, DB tuning.
ACCEPT: documented load-test report with bottleneck analysis and fixes.

## PHASE 10: Production hardening (weeks 17-20)
K8s manifests (Deployments, HPA, PDB, NetworkPolicy, secrets), Helm/Kustomize overlays, CI/CD with canary, OTel dashboards + alerts + SLOs, runbooks, security review (OWASP ASVS), backups/restore drill, usage metering + billing hooks (Stripe webhooks stub), admin endpoints.
ACCEPT: deploy to local kind cluster end-to-end; chaos test (kill pods/db failover) survives.

## Phase gating
No phase starts until previous ACCEPT items pass. Each phase ends with a learning doc + benchmark/eval snapshot.
