# 13. Testing, Evals, Observability

## 1. Test pyramid
| Level | Tools | What | Share |
|---|---|---|---|
| Unit | pytest, hypothesis | pure logic: chunkers, fusion (RRF), masking, token budgeting, SQL validator | 60% |
| Integration | testcontainers (Postgres+pgvector, Redis, MinIO, Qdrant), httpx AsyncClient | repositories, RLS, adapters contract suite, API endpoints | 30% |
| E2E | docker compose + scripted flows | upload -> ingest -> chat with citations | 8% |
| Load/Chaos | k6/Locust, toxiproxy | scale + resilience | 2% |
Rules: no real LLM calls in CI unit tests (use fakes/respx recorded cassettes); a **FakeLLM** with deterministic outputs; mark live-LLM tests `@pytest.mark.live`, run nightly.
Must-have critical tests: cross-tenant isolation (every endpoint), PII never in logs, SQL guard blocks destructive queries, auth refresh-reuse detection, adapter contract suite for all vector stores, idempotent ingestion.

## 2. Adapter contract tests
One abstract test class `VectorStoreContract` parametrised over all adapters: upsert/overwrite, search order, filters, delete, namespace isolation, dimension mismatch error, empty search, large batch. New adapter = inherit and pass.

## 3. RAG evaluation
Datasets: golden Q/A with ground-truth chunk ids (synthetic + human-reviewed), adversarial set (no-answer questions), multi-hop set, per-tenant sample (opt-in).
Metrics: retrieval (recall@k, precision@k, MRR, nDCG, hit rate); generation (faithfulness/groundedness, answer relevancy, correctness, context precision/recall via Ragas/DeepEval/LLM-as-judge with rubric; citation accuracy; refusal correctness).
Process: change -> run eval -> compare to baseline table -> accept only if no regression > threshold. LLM-judge caveats: use a stronger model, fixed rubric, spot-check humans, avoid self-preference bias.
Outputs to `docs/learning/benchmarks.md` auto-generated: config | recall@5 | MRR | faithfulness | p95 latency | cost/query.

## 4. Agent evals
Trajectory checks (expected tools called, step count), task success rate, tool-error rate, cost/steps, safety (red-team), HITL correctness. LangSmith datasets + experiments; pairwise comparisons.

## 5. Observability
- **Logs**: structlog JSON -> Loki. **Metrics**: Prometheus (RED + USE + LLM metrics). **Traces**: OpenTelemetry (FastAPI, SQLAlchemy, Redis, httpx auto-instrumentation) + LangSmith/Langfuse for LLM spans. Correlate by trace_id in logs.
- **Product analytics**: thumbs up/down, regenerate rate, citation clicks, abandonment.
- **Error tracking**: Sentry with PII scrubbing.
- **Dashboards**: API latency/errors, LLM provider health/cost, retrieval quality drift (online eval samples), queue lag, DB (connections, slow queries, bloat), vector store latency/recall canaries.
- **Drift/online eval**: sample 1-5% of production chats, judge faithfulness async, alert on drop.

## 6. Quality gates (CI)
coverage >= 80% (critical modules 90%), mypy strict, ruff, import-linter, no new high vulns, eval smoke subset (20 Qs) must pass thresholds, migration checks.
