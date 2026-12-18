# 04. Environment Setup (Docker-first, local Linux alternative)

## 1. Prerequisites
Linux/WSL2/macOS, Docker 24+ with Compose v2, Python 3.12, uv (`curl -LsSf https://astral.sh/uv/install.sh | sh`), make, git.
Optional: Ollama (local LLMs/embeddings), NVIDIA container toolkit (GPU).

## 2. docker-compose.yml (base) : agent must create
Services:
- `postgres`: image `pgvector/pgvector:pg16`, env POSTGRES_DB/USER/PASSWORD, volume `pgdata`, healthcheck `pg_isready`,
  command flags: `-c shared_preload_libraries=pg_stat_statements -c max_connections=200`.
- `pgbouncer` (profile `scale`): transaction pool mode, points to postgres.
- `redis`: `redis:7-alpine`, appendonly yes, healthcheck.
- `minio`: S3 API :9000, console :9001, bucket auto-create via `mc` init container.
- `api`: build ./backend, depends_on healthy postgres/redis, env_file .env, port 8000, command
  `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` (override file) / gunicorn in prod.
- `worker`: same image, command `celery -A app.workers.celery_app worker -l info -Q default,ingest,embed`.
- `qdrant` (profile `vectors`): `qdrant/qdrant`, ports 6333/6334. Also `weaviate`, `milvus`, `chroma` under same profile when those adapters are built.
- `otel-collector`, `prometheus`, `grafana`, `loki` (profile `obs`).
- `redpanda`, `debezium-connect` (profile `cdc`).
- `ollama` (profile `local-llm`).
Run: `docker compose --profile vectors --profile obs up -d`.

## 3. Dockerfile (backend) : multi-stage rules
Stage 1 builder: uv sync --frozen --no-dev into /app/.venv. Stage 2 runtime: python:3.12-slim, non-root user,
copy venv + app, `HEALTHCHECK`, no build tools. Pin versions. Image < 500MB where possible (use CPU-only torch unless GPU).

## 4. .env.example (all config keys)
```
APP_ENV=dev
APP_SECRET_KEY=change-me
DATABASE_URL=postgresql+asyncpg://nexus:nexus@postgres:5432/nexus
REDIS_URL=redis://redis:6379/0
S3_ENDPOINT=http://minio:9000
S3_BUCKET=nexus-docs
S3_ACCESS_KEY=minio
S3_SECRET_KEY=minio12345
LLM_PROVIDER=openai            # openai|anthropic|ollama
LLM_MODEL_CHAT=
LLM_MODEL_FAST=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
OLLAMA_BASE_URL=http://ollama:11434
EMBEDDING_PROVIDER=openai      # openai|cohere|bge|ollama
EMBEDDING_MODEL=
EMBEDDING_DIM=1536
VECTOR_STORE=pgvector          # pgvector|qdrant|weaviate|milvus|chroma|faiss
QDRANT_URL=http://qdrant:6333
RETRIEVER=hybrid               # dense|bm25|hybrid|mmr|multiquery|hyde|parent|selfquery
RERANKER=none                  # none|cross_encoder|cohere|bge
CHUNKER=recursive              # fixed|recursive|sentence_window|semantic|structure|parent_child
MEMORY_STRATEGY=summary_buffer # window|summary|summary_buffer|semantic|entity
CONTEXT_MAX_TOKENS=8000
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=nexus-dev
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
RATE_LIMIT_PER_MIN=60
PII_POLICY=mask                # mask|tokenise|block|off
```
Rule: each key maps to a typed field in Settings with validation; startup fails fast on invalid config.

## 5. Makefile targets
```
up: docker compose up -d --build        down: docker compose down
migrate: docker compose exec api alembic upgrade head
revision: alembic revision --autogenerate -m "$(m)"
test: pytest -q --cov=app           lint: ruff check . && ruff format --check . && mypy app
check: lint test                    seed: python scripts/seed.py
eval: python -m app.ai.evals.runners.run_all     bench: python scripts/bench_vectorstores.py
```

## 6. Local Linux (no Docker) alternative
Install postgresql-16 + pgvector (`apt install postgresql-16-pgvector`), redis-server, MinIO binary; create DB/user;
`uv sync`; `alembic upgrade head`; `uvicorn app.main:app --reload`; worker in another terminal. Use `.env` pointing to localhost.
Use Docker only for exotic services (Qdrant, Kafka).

## 7. Pre-commit & CI
pre-commit: ruff, ruff-format, mypy, detect-secrets, conventional-commits check.
CI (GitHub Actions): services postgres/redis; steps = install uv, ruff, mypy, import-linter, pytest with coverage >= 80%,
build Docker image, trivy scan. Nightly: evals + benchmarks (artifact upload).

## 8. First-run verification checklist
`make up` -> `curl localhost:8000/v1/health` returns ok with db/redis/s3 status -> `make migrate` -> `make test` green ->
OpenAPI visible at /docs.
