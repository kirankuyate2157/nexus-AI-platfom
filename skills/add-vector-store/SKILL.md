---
name: add-vector-store
description: Add a new vector DB adapter behind the VectorStore interface
---

# Add a vector store adapter
1. Read docs/03 (vector table) and docs/07 section 4.
2. Create backend/app/ai/vectorstores/<name>.py implementing domain/interfaces VectorStore (upsert, delete, search, count, ensure_collection, health).
3. Header comment: WHAT/WHY/WHEN/TRADE-OFFS (docs/14 section 5).
4. Register in vectorstores/factory.py and add VECTOR_STORE value to Settings + .env.example.
5. Add docker-compose service under profile 'vectors' if needed.
6. Subclass VectorStoreContract in tests/integration/ and make ALL contract tests pass.
7. Add to scripts/bench_vectorstores.py; run make bench; update docs/learning/benchmarks.md.
8. Update docs/03 table if guidance changed. Commit feat(vectorstore): add <name>.
