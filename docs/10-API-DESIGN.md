# 10. API Design (contract the future frontend consumes)

Base: `/v1`. Auth: `Authorization: Bearer <JWT>` or `X-API-Key`. All responses JSON; errors RFC 7807
`{type,title,status,detail,instance,request_id,errors[]}`.

## Endpoints
**Auth**: POST /auth/register, /auth/login, /auth/refresh, /auth/logout, GET /auth/me, OAuth: GET /auth/oauth/{provider}/start|callback.
**Tenants**: GET/PATCH /tenants/current, GET/POST/DELETE /tenants/current/members, POST /tenants/current/api-keys.
**Threads**: GET /threads?cursor=&limit=&q=, POST /threads, GET/PATCH/DELETE /threads/{id}, POST /threads/{id}/fork.
**Messages**: GET /threads/{id}/messages, POST /threads/{id}/messages (body: content, collection_ids[], agent, model?, stream bool, attachments[]), POST /messages/{id}/feedback.
**Collections/Documents**: CRUD /collections; POST /collections/{id}/documents (multipart or presigned init+complete), GET /documents/{id} (status), DELETE /documents/{id}, POST /documents/{id}/reindex, GET /search?q=&collection_id= (debug retrieval with scores).
**Memories**: GET/POST/PATCH/DELETE /memories.
**Agents/Tools**: GET /agents, GET /tools, POST /tool-approvals/{id} (HITL decision).
**Usage/Admin**: GET /usage?from=&to=, GET /admin/* (platform operators).
**Health**: GET /health (liveness), /ready (readiness), /metrics (Prometheus, internal only).

## SSE streaming contract (POST /threads/{id}/messages with Accept: text/event-stream)
Events (`event:` + JSON `data:`): `meta`(message ids), `token`(delta), `citation`, `tool_start`, `tool_end`, `approval_required`, `usage`, `done`, `error`. Heartbeat comment every 15s. Client disconnect cancels the task. Resume: `Last-Event-ID` optional later.

## Conventions
Cursor pagination `{items,next_cursor}`; filtering via query params; PATCH = JSON merge; soft delete returns 204; long jobs return 202 + status resource;
idempotency keys on POST; ETags for GET caching; rate-limit headers `X-RateLimit-*`, `Retry-After`; CORS allow-list; request size limits; pagination caps.

## Security
JWT 15 min; refresh rotation; Argon2id; lockout/backoff on login; RBAC matrix (owner>admin>member>viewer) in docs; scope checks per endpoint; audit sensitive actions; security headers; no tenant_id accepted from client body (derived from token).

## Versioning/deprecation
Additive changes only in v1; breaking = /v2; `Deprecation`/`Sunset` headers; changelog; contract tests with schemathesis against OpenAPI.

## Frontend placeholder
`frontend/README.md`: "Not implemented. Assume React or Next.js consuming /v1 (see docs/10). Generate typed client from OpenAPI (openapi-typescript) when starting."
