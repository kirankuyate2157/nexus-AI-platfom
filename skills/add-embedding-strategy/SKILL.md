---
name: add-embedding-strategy
description: Add an embedder or chunker strategy
---

# Add embedding/chunking strategy
Embedder: ai/embeddings/<name>.py implementing Embedder (embed_documents, embed_query, dim, model_id, max_batch). Handle prefixes, normalisation, batching, retry, cache key sha256(text+model_id).
Chunker: ai/ingestion/chunkers/<name>.py implementing Chunker (split(parsed_doc)->list[Chunk]) preserving metadata (doc id, page, section_path, ordinal).
Register in factory; config switch; tests; lab entry in notebooks; benchmark with scripts/bench_chunking.py; docs/07 updated.
