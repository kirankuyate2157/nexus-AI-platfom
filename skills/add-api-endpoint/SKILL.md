---
name: add-api-endpoint
description: Add a REST/SSE endpoint following layering
---

# Add endpoint
1. Schemas in api/v1/schemas. 2. Router function thin: validate, call service, map response. 3. Service in services/ uses repository interfaces. 4. Repository method in repositories/ (tenant-scoped; RLS relies on tenant context dependency).
5. RBAC dependency. 6. Errors via domain exceptions. 7. Integration test + cross-tenant test. 8. OpenAPI examples. 9. Update docs/10.
