# CLAUDE.md : Project rules for coding agents (Nexus)

## What this project is
Multi-tenant SaaS chat app: FastAPI + PostgreSQL + vector DBs + LangGraph agents + MCP tools.
It is ALSO a learning lab: every approach (chunking, embedding, retrieval, memory, guardrails...) is implemented
as a swappable module with explanatory comments. Backend only for now; `frontend/` is an empty placeholder.

## Always do
- Read docs/05-PHASES.md and work on ONE task at a time. Respect its acceptance criteria.
- Follow the layering: api -> services -> repositories/ai adapters -> db. Never skip layers. (docs/02, docs/14)
- Every new strategy = interface + >=2 implementations + factory registration + config switch + test + learning doc entry.
- Write learner-friendly comments: WHAT it does, WHY it exists, WHEN to use it, TRADE-OFFS. (docs/14 section 5)
- Type everything (mypy strict on app/), format with ruff, test with pytest. Async I/O only in request path.
- Every DB table has tenant_id + RLS policy. Every query is tenant-scoped. (docs/06)
- Never log secrets/PII. All user text passes the guardrail pipeline before any LLM call. (docs/09)
- After finishing a task: run `make check`, update docs/ if behaviour changed, add an ADR in docs/adr/ for architectural choices, commit with Conventional Commits.

## Never do
- No business logic in routers. No SQL in services. No framework imports in domain/.
- No hardcoded model names, keys, URLs: use app/core/config.py (pydantic-settings).
- No blocking calls (requests, sync DB) inside async paths. No giant functions (>50 lines) or god classes.
- Do not build frontend code. Do not add dependencies without a line in docs/03-TECH-DECISIONS.md.

## Commands
make up | make down | make migrate | make test | make lint | make check | make seed | make eval | make bench

## Definition of done
Tests green, lint/mypy clean, docs updated, migration included, comments explain why, acceptance criteria met.
