"""High-level RAG ingestion and retrieval pipeline."""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from app.rag.ingest import ingest_paths
from app.rag.store import ChromaDocumentStore


class RAGPipeline:
    """Compose extraction, chunking, local embeddings and Chroma retrieval."""

    def __init__(self, store: ChromaDocumentStore | None = None) -> None:
        self.store = store or ChromaDocumentStore()

    def ingest(self, paths: Iterable[str | Path]) -> int:
        """Ingest files and return the number of stored text chunks."""
        records = ingest_paths(paths)
        return self.store.add_documents(records)

    def search(self, query: str, *, top_k: int = 4) -> list[dict[str, object]]:
        """Return the nearest evidence chunks for a natural-language query."""
        return self.store.search(query, top_k=top_k)
