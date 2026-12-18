# Phase 0: Foundations

> Learning log for the first phase. Each phase ends with one of these
> (docs/14 section 5): concept, diagram, walkthrough, experiments, mistakes, exercises.

## What this phase built

A runnable, checked, containerised skeleton with no product features yet:

| Piece | Where | Why |
|---|---|---|
| uv + Python 3.14 environment | `backend/pyproject.toml`, `uv.lock` | reproducible installs, one fast tool |
| Layered package skeleton | `backend/app/{api,services,domain,repositories,db,ai,...}` | docs/02 structure, enforced by import-linter |
| Lint/format/types | ruff, mypy `--strict`, import-linter | catch whole classes of bugs before tests |
| Tests + coverage | `backend/tests/`, pytest + pytest-asyncio | fast feedback loop |
| Local stack | `docker-compose.yml` (+ obs/cdc profiles) | Postgres+pgvector, Redis, S3 emulator |
| Typed config | `app/core/config.py` | 12-factor, fail fast on bad config |
| Structured logs | `app/core/logging.py` | JSON + secret redaction |
| RFC 7807 errors | `app/core/errors.py` | one standard error shape |
| Request context | `app/core/middleware.py` | request_id + timing on every log line |
| Health endpoint | `app/api/v1/health.py` | tells probes whether DB/Redis/S3 are reachable |
| Async DB layer | `app/db/{base,session}.py` | SQLAlchemy 2.0 + asyncpg pool |
| Migrations | `backend/alembic/` | versioned schema, up/down tested |

## Architecture at the end of Phase 0

```mermaid
flowchart LR
    C[curl / client] --> M[RequestContextMiddleware<br/>request_id + timing]
    M --> R[FastAPI router /v1]
    R --> H[GET /v1/health]
    H -->|SELECT 1| PG[(Postgres + pgvector)]
    H -->|PING| RD[(Redis)]
    H -->|HEAD bucket| S3[(S3 / Moto)]
    R -.->|errors| P[problem+json<br/>RFC 7807]
```

Request flow for an error: a service raises `NotFoundError` -> `register_exception_handlers`
maps it to `404` with `application/problem+json` -> the middleware has already put
`X-Request-ID` on the response, and the same id appears in the log line and the body.

## Walkthrough: the files that matter

1. **`backend/app/core/config.py`** - `Settings(BaseSettings)` declares every env var
   with a type. `get_settings()` is `lru_cache`d. The `database_url` validator rejects a
   sync driver, because a sync driver inside an async request would block the event loop.
2. **`backend/app/core/logging.py`** - structlog builds an event dict through processors.
   `add_redaction_processor` runs before the JSON renderer and masks keys matching
   `password|secret|token|api_key|authorization|...`. `SecretStr` fields never reach it
   unmasked because pydantic keeps them wrapped.
3. **`backend/app/core/middleware.py`** - a *pure ASGI* middleware. `BaseHTTPMiddleware`
   buffers responses in ways that break SSE streaming, and streaming chat is a Phase 2
   feature, so we pay the small extra complexity now.
4. **`backend/app/db/session.py`** - one engine (connection pool) per process, sessions
   per request. `pool_pre_ping=True` avoids stale-connection errors after DB restarts.
5. **`backend/alembic/versions/0001_initial_extensions.py`** - enables `vector`,
   `citext`, `pg_trgm`, `pgcrypto`. Extensions are DB-wide, so they go first.

## Experiments run in this phase

```bash
cd backend && uv sync --group dev
uv run ruff check . && uv run ruff format --check . && uv run mypy app
uv run lint-imports && uv run pytest
uv run alembic upgrade head     # needs the stack up
uv run alembic downgrade base && uv run alembic upgrade head
NEXUS_INTEGRATION=1 uv run pytest tests/integration
```

Results: 10 unit tests pass, 1 integration test passes with the stack up,
coverage ~81% on the skeleton.

## Environment notes (this machine)

- Shared services already own host ports 5432 (Postgres) and 6379/6380 (Redis), so
  this project maps **5433** and **6381**. Inside the compose network services still
  use their normal ports.
- MinIO images are no longer publicly pullable here; the object store is **Moto**
  (S3-compatible). See `docs/adr/0001-local-s3-emulator.md`.
- `make` is not installed on this machine; targets also work by running the commands
  directly (see the Makefile).

## Common mistakes this phase avoids

- **Reading `os.getenv` everywhere** -> untestable, unvalidated. One Settings object instead.
- **Logging the whole exception context** -> secrets leak. Redaction runs in the pipeline.
- **`BaseHTTPMiddleware` for streaming** -> SSE chunks get buffered. Pure ASGI instead.
- **Sync DB driver in async code** -> the event loop stalls under load. The validator rejects it.
- **Virtual-host S3 addressing against a local emulator** -> `ClientError`. Use path-style.

## Exercises

1. Add a `PATCH /v1/health` route that returns `405` and confirm it still returns problem+json.
2. Set `DATABASE_URL=postgresql://...` in `.env` and watch startup fail with the validator message.
3. Send `X-Request-ID: my-test` with curl and grep the server log for it.
4. Break import-linter on purpose: import `app.repositories` from `app/api` and run `uv run lint-imports`.
5. Read `app/core/logging.py` and add `email` to the redacted keys; add a unit test proving it.
