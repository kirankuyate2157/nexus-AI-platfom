# NEXUS HANDBOOK: Agentic RAG SaaS (Backend-First, Learning + Production)

This handbook is the **single source of truth** you give to a coding agent (Claude Code, Cursor, etc.).
Goal of the project: build a production-grade, multi-tenant **SaaS chat application with RAG + agents**
while learning every concept from basic to advanced, **by implementing each approach in code**.

## How to use with an agent
1. Create an empty repo `nexus/`. Copy this whole folder's contents into it (`CLAUDE.md` at the root, `docs/`, `skills/` -> `.claude/skills/` (each skill is a folder with SKILL.md)).
2. Tell the agent: "Read CLAUDE.md and docs/00 to docs/15 fully. Then execute docs/05-PHASES.md one task at a time, in order. After each task: run tests, update docs, commit."
3. Never skip the acceptance criteria. Never let the agent do two phases at once.
4. Frontend is OUT OF SCOPE for now (`frontend/` stays an empty placeholder with a README). Assume React/Next.js later; the API contract in docs/10 is what the frontend will consume.

## Document map (read in this order)
| # | File | What it gives |
|---|------|---------------|
| 00 | docs/00-PROJECT-BRIEF.md | Goals, scope, personas, non-goals, success metrics |
| 01 | docs/01-ARCHITECTURE.md | System design, layers, data flows, diagrams |
| 02 | docs/02-REPO-STRUCTURE.md | Every folder/file, its purpose, dependency rules |
| 03 | docs/03-TECH-DECISIONS.md | What / why / when for each technology (+ alternatives) |
| 04 | docs/04-ENVIRONMENT-SETUP.md | Docker, local Linux, env vars, Makefile |
| 05 | docs/05-PHASES.md | **The execution plan**: tasks, files, acceptance criteria |
| 06 | docs/06-DATABASE-DATA.md | Postgres schema, RLS, indexing, partitioning, migrations |
| 07 | docs/07-RAG-DEEP-DIVE.md | Chunking, embeddings, vector DBs, retrieval, query enhancement |
| 08 | docs/08-AGENTS-MEMORY.md | LangChain/LangGraph/LangSmith, memory, context overflow |
| 09 | docs/09-SAFETY-DATA-PROTECTION.md | Masking, sanitisation, guardrails, standards |
| 10 | docs/10-API-DESIGN.md | REST/SSE contract, auth, errors, versioning |
| 11 | docs/11-MCP-TOOLS-CDC.md | MCP servers, custom tools, filesystem, dynamic SQL, CDC |
| 12 | docs/12-SCALING-PRODUCTION.md | Millions of users, caching, queues, k8s, SRE |
| 13 | docs/13-TESTING-EVALS-OBSERVABILITY.md | Test pyramid, RAG evals, LangSmith, OTel |
| 14 | docs/14-CODING-STANDARDS.md | SOLID, patterns, comment style for learning |
| 15 | docs/15-LEARNING-PATH.md | Basic -> advanced curriculum with exercises |
| -  | CLAUDE.md | Short rules file the agent loads every session |
| -  | skills/*/SKILL.md | Repeatable playbooks (add vector store, add retriever, ...) |
# nexus-AI-platfom
