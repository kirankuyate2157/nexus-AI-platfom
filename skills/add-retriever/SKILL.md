---
name: add-retriever
description: Add a retrieval strategy
---

# Add a retriever
1. Read docs/07 section 5. 2. Implement Retriever protocol in ai/retrieval/<name>.py (async retrieve(query, filters, k) -> list[ScoredChunk]).
3. Compose existing retrievers instead of duplicating logic. 4. Register in factory + Settings RETRIEVER enum.
5. Unit test with fake store; integration test with pgvector. 6. Add to eval runner; record recall@k/MRR/latency/cost.
7. Document when-to-use in ai/retrieval/README.md decision table.
