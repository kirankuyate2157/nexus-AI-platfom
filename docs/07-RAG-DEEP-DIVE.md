# 07. RAG Deep Dive: Chunking, Embeddings, Vector DBs, Retrieval, Query Enhancement

Every section: WHAT -> WHY -> WHEN -> TRADE-OFFS -> HOW TO IMPLEMENT HERE -> HOW TO MEASURE.

## 1. The RAG pipeline in one picture
`ingest: parse -> clean -> chunk -> embed -> index` | `query: enhance -> retrieve -> rerank -> pack context -> generate -> cite`
Quality is bounded by the weakest stage; measure each stage separately (retrieval metrics vs generation metrics).

## 2. Chunking strategies
| Strategy | What | When | Trade-offs |
|---|---|---|---|
| Fixed-size (tokens/chars + overlap) | split every N tokens | baseline, homogeneous text | cuts mid-sentence, simple, fast |
| Recursive character | split by paragraph->sentence->word until size fits | default for prose | good general balance |
| Sentence-window | embed one sentence, return surrounding window | precise matching + context | more vectors, tuning window |
| Semantic | split where embedding similarity drops | topic-shifting docs | costs embeddings at ingest, variable sizes |
| Structure-aware | use headings/sections/tables/code AST | docs, markdown, HTML, code | needs good parser |
| Parent-child (small-to-big) | embed small chunks, return parent | long docs needing context | extra storage/join |
| Proposition-based | LLM rewrites into atomic facts | fact-dense KB | expensive, high precision |
| Late chunking | embed whole doc w/ long-context model then pool per chunk | long-context embedders | model support needed |
| Contextual chunks | LLM prepends 1-2 sentence doc context to each chunk before embedding | big recall gain on ambiguous chunks | LLM cost at ingest (use prompt caching) |
Guidance: start recursive 512 tokens / 10-15% overlap; tune with the chunking lab. Preserve metadata: doc id, page, section path, headings, ordinal.
Tables: keep as markdown/HTML in one chunk; images: caption via vision model or skip.

## 3. Embedding strategies
- **Dense** (OpenAI 3-small/large, Cohere, BGE-M3, E5, GTE, Nomic): semantic similarity. Default.
- **Sparse** (BM25, SPLADE): exact keywords, IDs, rare terms; complements dense (hybrid).
- **Multi-vector / late interaction** (ColBERT): token-level vectors, high accuracy, large index.
- **Matryoshka** (OpenAI v3, Nomic): truncate dims (e.g. 3072 -> 768) to save memory with small quality loss; also enables two-stage search (cheap short vector then full rerank).
- **Quantisation**: int8/binary embeddings + rescoring; 4-32x memory savings.
- **Multimodal** (CLIP, SigLIP, Cohere multimodal): image+text in one space.
- **Instruction/asymmetric** embeddings (E5: "query:" / "passage:" prefixes) : always apply the right prefix.
- **Domain fine-tuning**: contrastive fine-tune on your pairs when generic models plateau.
Rules: one embedding model per collection (store model+dim on `collections`); changing model = re-embed (versioned collections, blue/green re-index).
Normalise vectors for cosine/inner product. Cache embeddings by sha256(text+model). Batch (e.g. 64-256) with backoff.
Compare: use MTEB scores as a hint, but **evaluate on your data** via the benchmark script.

## 4. Vector DB usage & index theory
Distance: cosine (default), dot (normalised), L2. ANN indexes: **Flat** (exact; <100k), **HNSW** (graph; best recall/latency, RAM heavy; params m, ef_construction, ef_search), **IVF** (clusters; nlist/nprobe; needs training), **PQ** (compression), **DiskANN** (disk-based, huge scale).
Filtering: pre-filter vs post-filter vs filtered-HNSW; selective filters hurt recall in naive post-filtering. Tenant isolation: namespace/collection per tenant (small tenants share + filter on tenant_id payload).
Adapter contract (every store must pass identical tests): upsert idempotent by id; delete by id/filter; search returns (id, score, payload) sorted desc; filter on tenant_id/doc_id/metadata; count; health; `ensure_collection(dim, metric)`.
Benchmark script reports: build time, memory, QPS, p50/p95 latency, recall@10 vs Flat ground truth, filtered-search recall.

## 5. Retrieval approaches
1. **Dense top-k**: baseline.
2. **BM25 / Postgres FTS**: keyword precision.
3. **Hybrid + RRF**: run dense and sparse, fuse with Reciprocal Rank Fusion `score = Σ 1/(k+rank_i)` (k=60). Robust default for production.
4. **MMR**: balance relevance and diversity (lambda 0.5-0.7) to avoid duplicate chunks.
5. **Multi-query / RAG-Fusion**: LLM generates N paraphrases; retrieve each; RRF fuse. Helps vague queries; costs an LLM call.
6. **HyDE**: LLM writes a hypothetical answer; embed that. Helps short/abstract queries; can hallucinate-bias.
7. **Parent-document / small-to-big**: match small, return big.
8. **Self-query**: LLM converts "contracts from 2023 about X" into filter + query.
9. **Contextual retrieval**: contextualised chunks + hybrid + rerank (largest known quality jump).
10. **Reranking**: retrieve 30-100, rerank to 5-10 with cross-encoder (bge-reranker-v2, Cohere Rerank, or LLM listwise). Costs latency; usually the best precision gain.
11. **Graph RAG**: extract entities/relations into graph (Neo4j or Postgres tables); community summaries for global questions ("themes across corpus"). Heavy; use for corpus-level synthesis.
12. **Agentic / iterative RAG**: agent decides to retrieve again, use other tools (docs/08). **CRAG**: grade retrieval, fallback to web/other store. **Self-RAG**: model critiques own retrieval need.
13. **SQL / structured retrieval**: text-to-SQL for tabular data (docs/11).
14. **Recency/metadata boosting, ACL-aware filtering** (permissions on documents).

Decision cheat-sheet:
| Symptom | Try |
|---|---|
| Misses exact terms/IDs | hybrid (BM25) |
| Right doc, wrong chunk | contextual chunks, rerank |
| Duplicate chunks | MMR, dedupe |
| Short/ambiguous queries | multi-query, HyDE, condense |
| Needs surrounding context | parent-child, sentence window |
| Filter-like questions | self-query |
| Multi-hop questions | decomposition, agentic RAG |
| Corpus-wide questions | GraphRAG / summaries tree (RAPTOR) |

## 6. Query enhancement
- **Conversational condensing**: rewrite follow-up ("and its price?") into standalone using history. Always on in chat.
- **Rewrite/clean**: fix typos, expand acronyms/abbreviations (tenant glossary), remove chit-chat.
- **Step-back**: ask a more general question first to retrieve background principles.
- **Decomposition**: split multi-part questions into sub-queries; retrieve each; answer synthesis (also least-to-most).
- **Multi-query / HyDE**: see above.
- **Routing/intent classification**: small fast model decides: no-retrieval (chit-chat), single retrieval, multi-step agent, SQL tool, which collection. Saves cost/latency.
- **Entity & filter extraction**: dates, names -> metadata filters.
- **Guarding**: enhancement outputs are validated (length caps) and traced; keep original query too (union).
Cost control: run enhancement with the FAST model; cache by (tenant, normalised query, history hash).

## 7. Context building
Dedupe near-duplicates (cosine > 0.95) -> order (relevance, or lost-in-the-middle mitigation: best first and last) ->
pack to token budget -> attach `[1]..[n]` citation ids with doc/page -> instruct model to cite and to say "not found" if unsupported.
Compression: contextual compression (LLM/extractive) when budget tight.

## 8. Generation
Prompt template versioned; instruct grounded answering; structured output (answer + citations[]); temperature low for RAG;
streaming; post-check citations map to supplied chunks (faithfulness guard).

## 9. Evaluation (see docs/13)
Retrieval: recall@k, precision@k, MRR, nDCG. Generation: faithfulness, answer relevancy, context precision/recall, answer correctness.
Build golden set: sample chunks -> LLM generates Q/A -> human-review 20%. Track per-config results in a table; **decide with data**.

## 10. Hands-on labs
L1 chunk-size sweep (128/256/512/1024) vs recall. L2 dense vs BM25 vs hybrid. L3 reranker on/off latency vs precision.
L4 embedding model shootout (OpenAI vs BGE-M3 vs E5). L5 pgvector HNSW ef_search sweep. L6 HyDE vs multi-query. L7 contextual retrieval before/after.
