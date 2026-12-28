"""ChromaDB vector store with local Sentence Transformer embeddings."""
from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.config import get_settings


class LocalEmbeddingFunction:
    """Generate vectors locally; no hosted embedding API or paid key is used."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model = SentenceTransformer(model_name)

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self.model.encode(list(texts), normalize_embeddings=True)
        return vectors.tolist()


class ChromaDocumentStore:
    """Small persistent Chroma wrapper with injectable embeddings for tests."""

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        collection_name: str = "enterprise_demo",
        embedding_function: object | None = None,
    ) -> None:
        settings = get_settings()
        resolved_dir = persist_dir or settings.chroma_persist_dir
        self.client = chromadb.PersistentClient(path=str(resolved_dir))
        self.collection = self.client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )
        self.embedding_function = embedding_function or LocalEmbeddingFunction(
            settings.embedding_model
        )

    def add_documents(self, records: Sequence[dict[str, str]]) -> int:
        if not records:
            return 0
        ids = [record["id"] for record in records]
        texts = [record["text"] for record in records]
        vectors = self.embedding_function.encode(texts)  # type: ignore[attr-defined]
        self.collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=vectors,
            metadatas=[{"source": record.get("source", "unknown")} for record in records],
        )
        return len(records)

    def search(self, query: str, *, top_k: int = 4) -> list[dict[str, object]]:
        if not query.strip():
            raise ValueError("query must not be empty")
        if not 1 <= top_k <= 20:
            raise ValueError("top_k must be between 1 and 20")
        vector = self.embedding_function.encode([query])[0]  # type: ignore[attr-defined]
        result = self.collection.query(
            query_embeddings=[vector],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            {
                "id": ids[index],
                "text": documents[index],
                "source": metadatas[index].get("source", "unknown"),
                "distance": distances[index],
            }
            for index in range(len(ids))
        ]
