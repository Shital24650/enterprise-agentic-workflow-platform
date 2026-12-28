"""ChromaDB integration test with deterministic injected vectors."""
from app.rag.store import ChromaDocumentStore


class TinyEmbedding:
    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            values = [0.0, 0.0, 0.0, 0.0]
            for index, char in enumerate(text.lower()):
                values[index % 4] += (ord(char) % 31) / 31
            norm = sum(value * value for value in values) ** 0.5 or 1.0
            vectors.append([value / norm for value in values])
        return vectors


def test_chroma_upsert_and_similarity_search(tmp_path) -> None:
    store = ChromaDocumentStore(
        persist_dir=tmp_path / "chroma",
        collection_name="test_docs",
        embedding_function=TinyEmbedding(),
    )
    count = store.add_documents(
        [
            {"id": "doc-a", "text": "remote work policy approved devices", "source": "a.md"},
            {"id": "doc-b", "text": "annual leave approval manager", "source": "b.md"},
        ]
    )
    results = store.search("remote work", top_k=2)
    assert count == 2
    assert len(results) == 2
    assert {item["id"] for item in results} == {"doc-a", "doc-b"}
    assert all("distance" in item for item in results)
