"""Composition test for the RAG pipeline without external model downloads."""
from app.rag.pipeline import RAGPipeline


class FakeStore:
    def __init__(self) -> None:
        self.records = []

    def add_documents(self, records):
        self.records.extend(records)
        return len(records)

    @property
    def count(self):
        return len(self.records)

    def search(self, query, *, top_k=4):
        return [{"id": self.records[0]["id"], "text": self.records[0]["text"]}]


def test_pipeline_extracts_chunks_and_delegates_retrieval(tmp_path) -> None:
    source = tmp_path / "fixture.md"
    source.write_text("A synthetic document about secure remote work.", encoding="utf-8")
    store = FakeStore()
    pipeline = RAGPipeline(store=store)
    assert pipeline.ingest([source]) == 1
    results = pipeline.search("remote work")
    assert results[0]["text"] == "A synthetic document about secure remote work."
