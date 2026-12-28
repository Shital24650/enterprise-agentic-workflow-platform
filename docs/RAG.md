# Retrieval-augmented generation (RAG)

## Pipeline

1. `extract_text` reads UTF-8 TXT/Markdown or extracts page text from PDF.
2. `chunk_text` normalizes whitespace and splits content into overlapping character windows.
3. `LocalEmbeddingFunction` uses Sentence Transformers locally (default model: `all-MiniLM-L6-v2`).
4. `ChromaDocumentStore` persists vectors and source metadata in a local ChromaDB collection.
5. `search` embeds the query locally and returns nearest chunks with cosine distances.
6. The agent response provider receives retrieved evidence as context. The default mock provider echoes bounded evidence and refuses to invent context.

## Offline and cost behavior

There is no hosted embedding endpoint. The first run may download the open model weights from the model registry; subsequent runs can reuse the local cache. This does not require a paid API account, although network access may be needed for the initial model download. Unit tests use pure chunking/metric logic and do not download model weights.

## Retrieval evaluation

`app.evaluation.retrieval` calculates per-query precision and recall from retrieved IDs and labeled relevant IDs. The golden dataset and aggregate evaluation runner are being added in the evaluation milestone.

## Limitations

The current PDF extractor is text-based and cannot OCR scanned pages. Chunking is character-based rather than tokenizer-aware. Production deployments should add document-level ACL filtering, tenant separation, deletion propagation, PII controls, and retrieval-quality monitoring before indexing real enterprise data.
