# 03. Technology Decisions: What / Why / When

Format: **Choice** -> why -> when to use alternatives.

## Backend runtime
- **Python 3.12 + uv**: best AI ecosystem; uv = fast reproducible installs. Alt: poetry.
- **FastAPI**: async-native, Pydantic validation, OpenAPI for free, dependency injection, SSE/WebSocket. Alt: Litestar (faster, less ecosystem), Django (batteries, heavier async story).
- **Uvicorn workers under Gunicorn** (prod): process-level parallelism; set workers ≈ cores.
- **Pydantic v2 / pydantic-settings**: typed validation and config.

## Data
- **PostgreSQL 16**: relational, JSONB, RLS, partitioning, FTS, pgvector. One DB = fewer moving parts.
- **SQLAlchemy 2.0 async + asyncpg**: mature ORM + Core for raw performance; Alembic migrations. Alt: SQLModel (thin), raw SQL (max control) for hot paths.
- **PgBouncer** (transaction pooling): thousands of app connections -> few DB connections. Needed once pods > ~10.
- **Redis 7**: cache, rate limits, locks, pub/sub, Celery broker for small scale. Alt: Valkey/KeyDB.
- **MinIO/S3**: raw documents. Presigned URLs for upload/download.
- **Kafka/Redpanda** (optional, Phase 7+): CDC and event streaming; use when multiple consumers need change feeds.

## Vector databases (all behind `VectorStore`)
| DB | Use when | Strengths | Watch out |
|---|---|---|---|
| **pgvector (default)** | <~10M vectors, want one DB, transactional consistency with metadata | Simple ops, SQL filters, RLS, HNSW/IVFFlat | RAM for HNSW; recall tuning (ef_search) |
| **Qdrant** | Large scale, rich payload filtering, easy ops | Fast HNSW, quantisation, sparse+dense hybrid, great filtering | Separate service to run |
| **Weaviate** | Built-in hybrid + modules, GraphQL | Hybrid out of box, multi-tenancy | Heavier |
| **Milvus** | Billion-scale, GPU indexes | Many index types | Operational complexity |
| **Chroma** | Local prototyping, notebooks | Zero setup | Not for production scale |
| **FAISS** | In-process research, benchmarking indexes | Raw index algorithms (Flat, IVF, PQ, HNSW) | No persistence/filtering built in |
| **Pinecone** | Fully managed, no ops | Serverless, namespaces | Vendor lock-in, cost |
Decision rule: start pgvector; benchmark Qdrant at 1M+ vectors or filter-heavy loads; keep adapters so migration is a config change.

## AI orchestration
- **LangGraph**: stateful graphs, checkpointing (durable threads), human-in-the-loop, streaming. Use for agents.
- **LangChain (core components only)**: loaders, splitters, model wrappers, retrievers. Avoid deep chain magic: prefer explicit code where learning matters.
- **LangSmith**: tracing, datasets, evals, prompt hub. Alt: **Langfuse** (self-host, open source). Provide both via a tracer interface.
- **Plain Python agent loop**: implemented once as a learning baseline to show what LangGraph abstracts.
- Alternatives to study: LlamaIndex (RAG-first), PydanticAI (typed agents), DSPy (prompt optimisation), Haystack.

## LLM providers (behind `LLMProvider`)
OpenAI, Anthropic, Ollama (local), optional vLLM. Include router (cheap model for classification/rewrite, strong model for answer), fallback chain, token/cost accounting, prompt caching where supported.

## Embeddings (behind `Embedder`)
OpenAI text-embedding-3 (small/large, Matryoshka), Cohere embed, BGE-M3 / E5 / GTE via sentence-transformers or Ollama (local, free), SPLADE (sparse), ColBERT (multi-vector). See docs/07.

## Parsing
Docling or Unstructured for PDF/DOCX/PPTX/HTML layout-aware parsing; Tesseract/PaddleOCR for scans; trafilatura for web pages.

## Safety
Microsoft Presidio (PII), custom regex recognisers, spaCy NER, LLM-based classifiers for injection/moderation, optional Llama Guard / NeMo Guardrails / Guardrails-AI for study.

## Observability & ops
OpenTelemetry + Prometheus + Grafana + Loki; Sentry for errors; k6 or Locust for load; Docker -> Kubernetes (Helm/Kustomize); GitHub Actions CI.

## Testing
pytest, pytest-asyncio, httpx AsyncClient, testcontainers (real Postgres/Redis), hypothesis, Ragas/DeepEval/LangSmith evals, respx for mocking LLM HTTP.

## Auth
JWT access (15 min) + rotating refresh tokens (httpOnly cookie capable), Argon2 password hashing, OAuth2/OIDC (Google/GitHub) via authlib, RBAC (owner/admin/member/viewer), API keys (hashed). Alt: Keycloak/Auth0/Clerk if you do not want to own auth.
