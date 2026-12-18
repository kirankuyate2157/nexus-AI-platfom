# 02. Repository Structure (every folder, purpose, rules)

```
nexus/
├── CLAUDE.md                      # agent rules (always loaded)
├── README.md
├── Makefile                       # developer commands
├── docker-compose.yml             # base stack (postgres, redis, minio)
├── docker-compose.override.yml    # dev: hot reload, mounts
├── docker-compose.obs.yml         # profile: prometheus, grafana, otel, (langfuse optional)
├── docker-compose.kafka.yml       # profile: redpanda + debezium
├── .env.example
├── .pre-commit-config.yaml
├── .github/workflows/ci.yml
├── .claude/skills/                # copy of skills/*.md
├── docs/                          # this handbook + adr/ + learning/
├── backend/
│   ├── pyproject.toml             # uv-managed deps; ruff, mypy, pytest config
│   ├── Dockerfile                 # multi-stage, non-root
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py                # app factory, lifespan, middleware registration
│   │   ├── core/
│   │   │   ├── config.py          # Settings (pydantic-settings)
│   │   │   ├── logging.py         # structlog + redaction
│   │   │   ├── security.py        # JWT, password hashing, API keys
│   │   │   ├── errors.py          # domain exceptions + RFC7807 handlers
│   │   │   ├── deps.py            # FastAPI dependencies (db, current_user, tenant)
│   │   │   ├── middleware.py      # request-id, timing, rate-limit
│   │   │   └── telemetry.py       # OpenTelemetry setup
│   │   ├── api/v1/
│   │   │   ├── router.py
│   │   │   ├── auth.py  tenants.py  threads.py  messages.py
│   │   │   ├── documents.py  collections.py  memories.py
│   │   │   ├── agents.py  tools.py  usage.py  admin.py  health.py
│   │   │   └── schemas/           # pydantic request/response models
│   │   ├── domain/                # PURE PYTHON
│   │   │   ├── entities.py        # Tenant, User, Thread, Message, Document, Chunk, Memory
│   │   │   ├── value_objects.py
│   │   │   ├── events.py
│   │   │   └── interfaces/        # Protocols: VectorStore, Embedder, Retriever, Chunker,
│   │   │                          #   LLMProvider, MemoryStore, Guardrail, Tool, Cache, Queue
│   │   ├── services/              # use cases
│   │   │   ├── auth_service.py  thread_service.py  chat_service.py
│   │   │   ├── ingestion_service.py  retrieval_service.py  memory_service.py
│   │   │   ├── usage_service.py  tenant_service.py
│   │   ├── repositories/          # SQLAlchemy implementations of data interfaces
│   │   ├── db/
│   │   │   ├── base.py  session.py  models/  rls.sql  seeds/
│   │   ├── ai/
│   │   │   ├── llm/               # providers/ (openai, anthropic, ollama), router, fallback, cost
│   │   │   ├── embeddings/        # dense/, sparse/, multivector/, cache.py, factory.py
│   │   │   ├── vectorstores/      # pgvector.py qdrant.py weaviate.py milvus.py chroma.py faiss.py
│   │   │   ├── retrieval/         # dense, bm25, hybrid, mmr, multiquery, hyde, parent_doc, selfquery,
│   │   │   │                      #   contextual, rerankers/, graphrag/, fusion.py, factory.py
│   │   │   ├── query/             # condense, rewrite, stepback, decompose, router, intent
│   │   │   ├── ingestion/         # loaders/, parsers/, chunkers/, pipeline.py
│   │   │   ├── memory/            # window, summary, entity, semantic, episodic, manager.py
│   │   │   ├── agents/            # graphs/ (react, plan_execute, supervisor, rag_agent, crag), state.py
│   │   │   ├── guardrails/        # sanitise/, pii/, injection/, moderation/, output/, pipeline.py
│   │   │   ├── prompts/           # versioned prompt templates (jinja/yaml)
│   │   │   └── evals/             # datasets/, metrics/, runners/
│   │   ├── mcp/
│   │   │   ├── client.py  registry.py  permissions.py
│   │   ├── workers/               # celery_app.py tasks/ (ingest, embed, summarise, evals)
│   │   └── cdc/                   # outbox.py consumers/ debezium/
│   ├── tests/{unit,integration,e2e,load}/
│   └── scripts/                   # seed.py bench_vectorstores.py bench_chunking.py
├── mcp-servers/
│   ├── filesystem/  postgres_query/  custom_tools/
├── frontend/README.md             # EMPTY placeholder: "Not implemented. See docs/10 API."
├── infra/
│   ├── docker/  k8s/(base, overlays)  terraform/  grafana-dashboards/
└── notebooks/                     # chunking_lab.ipynb, embedding_lab.ipynb, retrieval_lab.ipynb
```

## Dependency rules (enforce with import-linter in CI)
1. `domain` imports nothing from the project.
2. `services` import `domain` only (plus stdlib/typing). They receive adapters via constructor injection.
3. `api` imports `services`, `domain`, `core`. Never `repositories` or `ai/*` directly.
4. `repositories` and `ai/*` import `domain` (to implement interfaces) and `db`.
5. `workers` import `services`. `mcp` imports `domain` interfaces.

## Naming conventions
Files snake_case; classes PascalCase; interfaces named by capability (`VectorStore`, not `IVectorStore`);
implementations named `<Tech><Capability>` (`QdrantVectorStore`, `HybridRetriever`); factories `build_<thing>(settings)`.

## The "strategy module" template (used everywhere in ai/)
```
ai/<area>/
  base.py        # the interface re-exported from domain + shared helpers
  <impl_a>.py    # basic implementation (heavily commented)
  <impl_b>.py    # intermediate
  <impl_c>.py    # advanced
  factory.py     # registry: name -> constructor, chosen by Settings
  README.md      # when to use which, trade-offs, benchmark table
```
