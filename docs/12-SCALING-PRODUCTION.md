# 12. Scaling to Millions of Users & Production Operations

## 1. Capacity thinking
Estimate: 1M MAU, 10% DAU = 100k; peak concurrent streams ≈ 2-5k; avg 8 messages/session. The bottleneck is **LLM provider throughput/cost and long-lived SSE connections**, not CRUD. Model: connections per pod (async ~1-2k), CPU for tokenisation/guardrails, DB connection budget, vector QPS, embedding throughput.
Write a capacity spreadsheet (docs/learning/capacity.md): per-request cost (tokens, DB ops, vector queries), then scale each tier.

## 2. Stateless API
No local state; sessions in JWT/Redis; sticky sessions not needed (SSE is per-request). Horizontal Pod Autoscaler on CPU + in-flight requests. Graceful shutdown (drain SSE, `terminationGracePeriodSeconds`), readiness gates. Keep-alive tuning; LB idle timeout > heartbeat interval.

## 3. Async & queues
Heavy work off the request path: ingestion, embedding, summarisation, memory extraction, evals, exports. Celery/Arq with separate queues + priorities (interactive > batch), concurrency limits, retries/backoff, DLQ, idempotency, visibility timeout. Scale workers on queue depth (KEDA). Backpressure: reject/queue uploads when depth high; per-tenant fair-share to avoid noisy neighbours.

## 4. Caching layers (with invalidation rules)
| Layer | Key | TTL/invalidate |
|---|---|---|
| Embedding cache | sha256(text+model) | long; model version in key |
| Retrieval cache | (tenant, collection version, query hash, params) | invalidate on collection change (version bump via CDC) |
| Semantic answer cache | embedding of query + threshold | short; only for non-personalised FAQ; per-tenant |
| LLM prompt caching | provider feature | order prompt stable-first |
| HTTP/ETag | GET resources | conditional requests |
| Auth/permission cache | user -> roles | short TTL |
Beware: cache poisoning, cross-tenant key collisions (always include tenant), stale ACLs.

## 5. Database scaling path
1) Tune queries/indexes. 2) PgBouncer. 3) Read replicas for reads/analytics/text-to-SQL (handle lag; read-your-writes via primary for recent). 4) Partition big tables. 5) Archive cold data. 6) Move vectors to Qdrant/Milvus when >10M vectors or filtered-search latency hurts. 7) Tenant-based sharding / dedicated DB for large tenants (Citus or app-level routing). 8) Separate OLTP from analytics (ClickHouse/warehouse via CDC).
Redis: cluster mode, separate instances for cache vs queue vs rate-limit.

## 5b. LLM-specific scaling
Provider rate limits: client-side token bucket + queue; multi-key/multi-provider pool; fallback chain; request hedging (rare); model routing (small->large); batch APIs for offline jobs; streaming to improve perceived latency; prompt caching; response length caps; per-tenant budgets/quotas with graceful errors. Self-host option: vLLM/TGI with autoscaled GPU nodes, continuous batching.

## 6. Resilience
Timeouts everywhere; retries only for idempotent/safe ops with jitter; circuit breakers; bulkheads (separate pools for LLM, vector, DB); load shedding (429/503 with Retry-After) before collapse; feature flags/kill switches (disable rerank, agents, tools); multi-AZ; chaos tests.

## 7. Kubernetes layout (infra/k8s)
Deployments: api, worker(s), scheduler; HPA/KEDA; PodDisruptionBudgets; resource requests/limits; liveness/readiness/startup probes; NetworkPolicies (api->db only); secrets via External Secrets/Sealed Secrets; Ingress + TLS (cert-manager); ConfigMaps; Kustomize overlays dev/stage/prod; managed Postgres/Redis recommended; migrations as pre-deploy Job; canary/blue-green via Argo Rollouts.

## 8. CI/CD
PR: lint, types, import-linter, unit+integration, contract tests, security scan (trivy, pip-audit, bandit), build image. Main: deploy to staging, smoke + eval suite gate (fail if faithfulness/recall regress > threshold), manual/auto promote, DB migration job, rollback plan (previous image + backward-compatible migrations).

## 9. Observability & SLOs
Golden signals per service; LLM metrics: TTFT, tokens/s, cost per request/tenant, error rate by provider, cache hit rates, retrieval latency, queue lag, guardrail block rates, eval scores. SLOs: availability 99.9%, TTFT p95, ingestion time p95. Alerts on burn rate. Dashboards in infra/grafana-dashboards. Runbooks for: provider outage, DB failover, queue backlog, vector store degraded, cost spike.

## 10. Cost control
Per-tenant metering (`usage_events`), budgets + alerts, model routing, caching, shorter contexts, batch embeddings, quantised vectors, spot nodes for workers, autoscale to zero where possible, weekly cost review.

## 11. Multi-tenancy at scale
Noisy neighbour controls (rate, concurrency, queue fairness), per-tenant feature flags and limits by plan, tenant-aware caching and metrics (label cardinality control: use tenant tier not id in Prometheus), data residency option (region-pinned stacks), enterprise isolation tier.

## 12. Load testing (Phase 9)
k6/Locust scenarios: login, create thread, streamed chat (long-lived), upload+ingest, retrieval-only. Use a **fake LLM server** (configurable latency/tokens) to isolate your system. Record p50/p95/p99, errors, saturation (CPU, DB conns, Redis ops). Fix the top bottleneck, rerun; document each iteration.
