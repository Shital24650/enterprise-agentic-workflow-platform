# Retrieval-augmented generation (RAG)

## Ingestion and storage

1. `extract_text` reads UTF-8 TXT/Markdown or extracts text from PDF pages.
2. `chunk_text` normalizes whitespace and splits content into overlapping character windows.
3. `LocalEmbeddingFunction` uses Sentence Transformers locally (default: `all-MiniLM-L6-v2`).
4. `ChromaDocumentStore` persists vectors and source metadata in a local ChromaDB collection.
5. `search` embeds a query locally and returns nearest chunks with cosine distances.

The embedding model is initialized lazily. An empty collection can be checked without downloading model weights. The first real embedding operation may download the model files; no hosted embedding API or paid API credit is required.

## LangGraph integration

For document and policy intents, the graph invokes `retrieve_rag`, which calls `RAGPipeline.search(query, top_k=4)`. Results with cosine distance above 0.70 are rejected. Accepted chunks are formatted with their chunk ID and source name, placed in the typed workflow context, and passed to the answer-generation node. The response includes the retrieved source IDs.

If the collection is empty, no result passes the relevance threshold, or retrieval raises an exception, the graph records a RAG error when applicable and falls back to the allowlisted synthetic document/policy search tool. Ticket intents route directly to the synthetic ticket tool.

## Evaluation

`app.evaluation.retrieval` calculates set-based precision and recall against labeled relevant chunk IDs. The Chroma-to-agent integration test ingests three synthetic documents, tests three labeled queries and asserts precision and recall against the known fixture source IDs. These results are deterministic test-fixture measurements, not a production retrieval benchmark.

## Limitations

- PDF extraction is text-based and cannot OCR scanned pages.
- Chunking is character-based rather than tokenizer-aware.
- The 0.70 distance threshold is a demo heuristic, not a tuned production threshold.
- Tests use a deterministic token-hash embedding, not the configured Sentence Transformer model.
- Production deployments need document ACL filtering, tenant separation, deletion propagation, PII controls, retrieval-quality monitoring and embedding/model versioning before indexing real enterprise data.
