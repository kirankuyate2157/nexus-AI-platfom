# 06. Database & Data Management

## 1. Principles
Normalised OLTP schema; UUIDv7 primary keys (time-ordered, index friendly); `created_at/updated_at` everywhere;
soft delete (`deleted_at`) for user-facing data; every table has `tenant_id`; money/usage as integers (micro-units).

## 2. Core tables
```
tenants(id, name, slug, plan, settings jsonb, created_at)
users(id, email citext unique, password_hash, name, is_active, created_at)
memberships(id, tenant_id, user_id, role)            -- role: owner|admin|member|viewer
api_keys(id, tenant_id, name, key_hash, scopes[], last_used_at, revoked_at)
threads(id, tenant_id, user_id, title, metadata jsonb, archived_at, created_at)
messages(id, tenant_id, thread_id, role, content, content_masked, tool_calls jsonb, citations jsonb,
         tokens_in, tokens_out, model, latency_ms, created_at)      -- PARTITION BY RANGE(created_at) monthly
collections(id, tenant_id, name, description, embedding_model, embedding_dim, chunker, vector_store, settings jsonb)
documents(id, tenant_id, collection_id, filename, mime, size, sha256, s3_key, status, error, page_count, created_at)
chunks(id, tenant_id, document_id, ordinal, text, token_count, metadata jsonb, parent_id, embedding vector(N), tsv tsvector)
memories(id, tenant_id, user_id, kind, text, importance, embedding vector, source_thread_id, last_accessed_at, created_at)
usage_events(id, tenant_id, user_id, kind, quantity, cost_micros, model, created_at)   -- PARTITIONED
outbox(id, tenant_id, aggregate, aggregate_id, event_type, payload jsonb, created_at, processed_at)
audit_log(id, tenant_id, actor_id, action, target, ip, metadata jsonb, created_at)
langgraph checkpoints tables (created by PostgresSaver.setup())
```
Why `chunks.embedding` lives in Postgres even if another vector DB is used: it is the **source of truth** and lets you
re-index to any vector DB without re-embedding. External stores hold copies.

## 3. Row-Level Security (isolation guarantee)
```sql
ALTER TABLE threads ENABLE ROW LEVEL SECURITY;
ALTER TABLE threads FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON threads
  USING (tenant_id = current_setting('app.tenant_id')::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
```
App connects with a NON-superuser role (superusers bypass RLS). Per request: `SET LOCAL app.tenant_id = '<uuid>'`
inside the transaction (dependency does this). Test: a cross-tenant read test must return 0 rows; add to CI as a critical test.

## 4. Indexing playbook (with WHY)
| Need | Index | Note |
|---|---|---|
| list threads per user | btree (tenant_id, user_id, created_at DESC) | covers sort |
| messages by thread | btree (thread_id, created_at) per partition | |
| vector ANN | HNSW `USING hnsw (embedding vector_cosine_ops) WITH (m=16, ef_construction=64)`; query `SET hnsw.ef_search=40..200` | higher ef = better recall, slower |
| vector big/bulk-load | IVFFlat (lists ≈ sqrt(rows)), build after load | `SET ivfflat.probes` |
| keyword search | GIN on `tsv` (generated column `to_tsvector('english', text)`) | BM25-like via ts_rank_cd; or pg_search/ParadeDB |
| JSON filters | GIN on metadata jsonb_path_ops | |
| metadata + vector filter | partial/ composite + `iterative_scan` (pgvector 0.8) | filtered ANN is the hard problem |
| usage rollups | BRIN on created_at / materialised view daily | |
Always verify with `EXPLAIN (ANALYZE, BUFFERS)`; learning exercise in docs/15.

## 5. Partitioning & retention
`messages` and `usage_events` partitioned monthly (pg_partman or script). Retention job detaches/archives partitions older
than plan limit (to S3 Parquet). Benefits: fast deletes, smaller indexes, easier vacuum.

## 6. Migrations (Alembic)
One migration per change; never edit applied migrations; autogenerate then hand-review; RLS + extensions in explicit
migrations; zero-downtime pattern = expand (add nullable) -> backfill -> switch code -> contract (drop). CI runs
`alembic upgrade head` on empty DB and `alembic downgrade -1` sanity check.

## 7. Repository pattern
Interface in domain (`ThreadRepository`), SQLAlchemy impl in repositories/. Methods are use-case shaped
(`list_for_user`, `append_message`) not generic CRUD. Unit of Work wraps a session/transaction; services commit once.
Use `selectinload` to avoid N+1; use Core `insert().values(list)` for bulk (chunks); `COPY` for huge loads.

## 8. Connection management
SQLAlchemy async engine: pool_size 10, max_overflow 20 per pod; PgBouncer in front for scale (note: transaction pooling
requires `SET LOCAL` not `SET`, and disabling prepared statement cache in asyncpg: `statement_cache_size=0`).

## 9. Backup / DR
PITR with WAL archiving (pgBackRest/wal-g), daily base backup, restore drills monthly, RPO <= 5 min, RTO <= 1h.
Vector stores are rebuildable from Postgres chunks (re-index job).

## 10. Dynamic query & optimisation lab (hands-on)
Seed 5M messages + 2M chunks (scripts/seed.py --scale). Tasks: find slow queries via pg_stat_statements; add/drop an
index and compare plans; compare HNSW vs IVFFlat recall/latency; show partition pruning; show effect of PgBouncer under load.
