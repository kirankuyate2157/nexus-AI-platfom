# Developer commands (docs/04 section 5). Run from the repo root.
# The backend lives in backend/ with its own uv-managed virtualenv.
BACKEND := backend
COMPOSE := docker compose
PY := cd $(BACKEND) && uv run

.PHONY: setup up down logs migrate revision test lint check seed eval bench

## setup: install backend dependencies into backend/.venv
setup:
	cd $(BACKEND) && uv sync --group dev

## up: start the local stack (postgres, redis, minio, api)
up:
	$(COMPOSE) up -d --build

## down: stop the local stack
down:
	$(COMPOSE) down

## logs: follow api/worker logs
logs:
	$(COMPOSE) logs -f api

## migrate: apply DB migrations inside the api container
migrate:
	$(COMPOSE) exec api alembic upgrade head

## revision: autogenerate a migration, e.g. make revision m="add users"
revision:
	cd $(BACKEND) && uv run alembic revision --autogenerate -m "$(m)"

## test: run the test suite with coverage
test:
	$(PY) pytest

## lint: ruff + format check + mypy strict + import-linter
lint:
	$(PY) ruff check .
	$(PY) ruff format --check .
	$(PY) mypy app
	$(PY) lint-imports

## check: everything CI runs
check: lint test

## seed: load demo data (Phase 1+)
seed:
	$(PY) python scripts/seed.py

## eval: run RAG evaluations (Phase 4+)
eval:
	$(PY) python -m app.ai.evals.runners.run_all

## bench: benchmark vector stores / chunkers (Phase 4+)
bench:
	$(PY) python scripts/bench_vectorstores.py
