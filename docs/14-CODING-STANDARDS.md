# 14. Coding Standards, SOLID, Patterns, Learner-Friendly Comments

## 1. SOLID with concrete examples in this repo
- **S** Single Responsibility: `Chunker` only splits; `Embedder` only embeds; `IngestionPipeline` composes them. A class that parses AND embeds is a bug.
- **O** Open/Closed: new vector DB = new file + factory registration; no edits in services.
- **L** Liskov: every `VectorStore` honours the same contract (tests enforce). Subclass never strengthens preconditions.
- **I** Interface Segregation: `Searchable`, `Upsertable`, `HybridSearchable` Protocols; BM25-only store need not implement upsert-vectors.
- **D** Dependency Inversion: `ChatService(llm: LLMProvider, retriever: Retriever, memory: MemoryManager)`; concrete choices made in composition root (`core/deps.py`, `build_*` factories).

## 2. Patterns used (and where)
Strategy (chunkers, retrievers, memory), Factory/Registry (providers, stores), Adapter (vector DBs, LLMs), Repository + Unit of Work (DB), Decorator (retry, cache, tracing wrappers around providers), Chain of Responsibility (guardrail pipeline), Observer/Event (domain events, outbox), Circuit Breaker, Template Method (ingestion pipeline steps), Facade (RetrievalService), Command (tool calls), State (LangGraph).

## 3. Python style
Python 3.12; full type hints; `from __future__ import annotations`; dataclasses/Pydantic for data; Protocol for interfaces; `async def` for I/O; no mutable defaults; small functions (<50 lines), small files (<400 lines); explicit errors (custom exception hierarchy); no `print`; no bare `except`; `pathlib`; context managers for resources; dependency injection instead of globals; pure functions for logic (easy to test).
Tooling: ruff (lint+format), mypy --strict for app/, pytest, import-linter, pre-commit.

## 4. Git & process
Trunk-based with short branches; Conventional Commits (`feat(retrieval): add RRF fusion`); PR template (what/why/tests/docs/ADR); one logical change per commit; CHANGELOG automated; ADR for architectural decisions; semantic versioning of API.

## 5. COMMENT STYLE FOR LEARNING (mandatory for ai/ and core modules)
Every strategy file starts with a header:
```python
"""
HybridRetriever: dense + keyword search fused with Reciprocal Rank Fusion (RRF).

WHAT   Runs two searches (vector similarity and BM25/FTS) and merges rankings.
WHY    Dense search misses exact tokens (IDs, names); BM25 misses paraphrases. Together they cover both.
WHEN   Default for production. Skip if corpus is tiny or purely conceptual.
HOW    score(d) = sum(1 / (k + rank_i(d))) over each ranked list; k=60 damps top-rank dominance.
TRADE-OFFS  2 queries (more latency), needs both indexes; tune k and candidate pool size.
METRICS See docs/learning/benchmarks.md  (hybrid +X% recall@5 vs dense on our corpus).
SEE ALSO  docs/07 section 5, ai/retrieval/dense.py, ai/retrieval/rerankers/
"""
```
Inline comments explain **why**, not what; tricky lines get "GOTCHA:" notes; each public function has a Google-style docstring with Args/Returns/Raises and a tiny usage example for learning modules; link to docs sections; mention alternatives rejected.
Each phase adds `docs/learning/NN-topic.md`: concept, diagram (Mermaid), code walkthrough with file links, experiment results, common mistakes, exercises.

## 6. Error handling
Domain exceptions (`NotFound`, `PermissionDenied`, `ValidationFailed`, `ProviderUnavailable`, `QuotaExceeded`, `GuardrailBlocked`) mapped to HTTP in one place. Never leak internals. Include `request_id`. Retries only inside adapters.

## 7. Config & secrets
Typed Settings; no `os.getenv` outside config.py; secrets never logged (SecretStr); per-environment overrides.

## 8. Performance habits
Batch I/O, avoid N+1, stream where possible, `asyncio.gather` for independent calls (retrieval + memory), bound concurrency with semaphores, avoid CPU-heavy work in event loop (use threadpool/process pool/worker), profile before optimising (py-spy, cProfile).

## 9. Review checklist (agent self-review before commit)
Layering respected? Tenant scoped? Tests + contract tests? Types/lint clean? PII safe? Docs/ADR/learning doc updated? Comments explain why? Config via Settings? Error paths tested? Migration included and reversible?
