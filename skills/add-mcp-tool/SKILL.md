---
name: add-mcp-tool
description: Add an MCP server tool or in-process tool
---

# Add a tool
1. Decide in-process vs MCP (docs/11 section 1). 2. Define name, clear description with examples, Pydantic args, timeout, scope, approval-required flag.
3. Validate and sandbox inputs (paths, SQL, URLs). 4. Return structured, size-capped output; errors as structured text.
5. Register in mcp/registry.py with per-tenant permission. 6. Tests incl. malicious inputs. 7. Audit logging verified. 8. Document in docs/11.
