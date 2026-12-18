# 11. MCP Servers, Custom Tools, Local Files, Dynamic DB Queries, CDC

## 1. MCP (Model Context Protocol) basics
WHAT: open protocol: **host** (our API/agent) runs **clients** that connect to **servers** exposing **tools** (actions), **resources** (read data), **prompts** (templates). Transports: **stdio** (local subprocess), **streamable HTTP** (remote, auth via OAuth/bearer).
WHY: standard plug-in layer; tools reusable across agents/clients; isolation (server is a separate process).
WHEN: tools needing separate trust boundary, reuse across apps, or third-party integrations. Use plain in-process Python tools for tiny, trusted logic.
Compare: in-process tool (fast, simple) vs MCP stdio (isolated, local) vs MCP HTTP (remote, multi-tenant, auth, network cost).

## 2. Build servers (Python FastMCP) in mcp-servers/
### 2.1 filesystem server (local file handling)
Tools: `list_dir`, `read_file`(max bytes, text/binary guard), `search_files`(glob/grep), `write_file`(disabled by default; needs approval), `stat`.
Safety: root sandbox (`resolve()` + `is_relative_to(root)` to block `../` and symlink escape), deny-list (`.env`, keys), size limits, read-only default, per-tenant roots, audit log.
Resources: `file://` listing. Watcher: watchfiles -> enqueue ingestion on change (hash-based incremental, delete handling).
### 2.2 postgres_query server (dynamic SQL)
Tools: `describe_schema(tables?)`, `run_select(sql, params)`, `explain(sql)`, `sample_rows(table)`.
Guards: connects with **read-only role**, restricted schemas/views, `SET statement_timeout`, `default_transaction_read_only=on`, row limit (wrap in `LIMIT`), parse with **sqlglot** (allow SELECT only; reject DDL/DML, multiple statements, `pg_sleep`, functions allow-list), `EXPLAIN` cost threshold, mask PII columns (column policy), RLS applied via tenant setting.
### 2.3 custom_tools server
Examples: calculator, unit/currency converter, web fetch (SSRF-safe, allow-list, robots, size limit), document summariser, calendar stub, email draft (approval). Each has JSON-schema args and tests.

## 3. MCP client in the API
`mcp/client.py` manages sessions (connection pool, health, reconnect, timeouts); `registry.py` maps tenant -> enabled servers/tools; `permissions.py` enforces scopes + HITL requirement; tools converted to LangChain/LangGraph tools (`langchain-mcp-adapters`) and to our `Tool` interface. Namespacing `server.tool`. Tool-list caching with TTL. Output size caps and truncation/offload (docs/08 6).
Security: treat tool descriptions/outputs as untrusted (tool poisoning); pin server versions; allow-list commands for stdio; secrets via env not args; per-call audit (who, tool, args hash, duration, result size).

## 4. Dynamic DB querying approaches (compare all)
| Approach | How | Pros | Cons |
|---|---|---|---|
| Fixed parameterised queries as tools | `get_orders(customer_id, date_range)` | safest, fast | rigid |
| Semantic layer / metrics definitions | model chooses metric+dimensions; code generates SQL | governed, consistent | build effort |
| Text-to-SQL w/ schema in prompt | LLM writes SQL | flexible | wrong/unsafe SQL, large schemas |
| Text-to-SQL w/ schema RAG | retrieve relevant tables/columns/examples (few-shot) | scales to big schemas | retrieval quality |
| Agentic SQL (explore -> write -> run -> fix) | LangGraph loop w/ describe/explain/run tools | self-correcting | multi-call cost |
| Views / materialised views exposed | curated read models | perf + safety | maintenance |
Pipeline: question -> schema linking (retrieve tables) -> SQL generation (+examples) -> validate (sqlglot AST, allow-list) -> EXPLAIN cost guard -> run on read replica w/ timeout -> result size cap -> summarise (never dump raw >N rows) -> cite query used.
Optimisation topics: indexes, query plans, avoiding N+1, pagination (keyset), covering indexes, partial indexes, materialised views, caching results by (sql hash, params, data version), read replicas, connection pooling, partition pruning, `pg_stat_statements`, auto_explain, vacuum/analyze, bloat.

## 5. CDC (Change Data Capture) : approaches
| Approach | How | Use when | Notes |
|---|---|---|---|
| **Outbox pattern** | write business row + outbox row in one tx; worker publishes | default; app-owned events | exactly-once-ish via idempotent consumers |
| **Postgres LISTEN/NOTIFY** | trigger notifies channel | low volume, simple | not durable; payload 8KB |
| **Logical decoding (wal2json/pgoutput) + Debezium** | stream WAL to Kafka | many consumers, full table changes, legacy writers | ops heavier; needs `wal_level=logical`, replication slot monitoring |
| **Polling by updated_at** | periodic query | simplest, tolerates anything | misses hard deletes, latency, load |
| **Triggers -> audit table** | trigger writes changes | auditing | write amplification |
Use cases here: keep vector index in sync when `documents/chunks` change or are deleted; invalidate caches; feed analytics; propagate erasure.
Design rules: events have id, type, version, occurred_at, tenant_id, payload; consumers idempotent (dedupe by event id); ordering per aggregate key; DLQ + retry; replay capability; schema evolution (add fields only); monitor lag and replication slot size.
Implement: (a) outbox + Celery publisher, (b) Debezium -> Redpanda -> Python consumer (aiokafka) updating vector stores, (c) compare latency/ops complexity in docs/learning/cdc.md.

## 6. Knowledge base management
Collections (per team/topic), ingestion sources (upload, URL crawl, folder watch, DB tables, SaaS connectors via MCP), versioning (document versions; chunk lineage), freshness (re-crawl schedule, TTL), dedupe (sha256 + near-dup MinHash), quality dashboard (parse failures, empty chunks, avg chunk size), re-embedding workflow (new collection version -> backfill -> atomic alias swap), deletion propagation, ACL sync, source attribution.

## 7. Labs
M1 build fs server + attack it with `../../etc/passwd` and symlinks. M2 text-to-SQL red team (DROP, pg_sleep, huge joins). M3 MCP stdio vs HTTP latency. M4 CDC lag measurement (outbox vs Debezium). M5 kill consumer, replay events, verify idempotency.
