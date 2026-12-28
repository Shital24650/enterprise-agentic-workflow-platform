"""RAG chunking and metric tests that do not download model weights."""
import pytest

from app.evaluation.retrieval import evaluate_retriever, retrieval_precision_recall
from app.rag.ingest import chunk_text


def test_chunking_preserves_content_and_overlap() -> None:
    text = " ".join(f"word{i}" for i in range(30))
    chunks = chunk_text(text, chunk_size=45, overlap=10)
    assert len(chunks) > 1
    assert chunks[0].split()[-1] in chunks[1].split()[:2]


def test_chunking_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=10, overlap=10)


def test_empty_text_has_no_chunks() -> None:
    assert chunk_text("  \n ") == []


def test_retrieval_precision_and_recall() -> None:
    metrics = retrieval_precision_recall(["a", "b", "c"], ["b", "c", "d"])
    assert metrics == {"precision": 2 / 3, "recall": 2 / 3}



def test_retriever_evaluation_measures_precision_and_recall() -> None:
    def fake_retriever(query: str, top_k: int):
        return [{"id": "doc-1"}, {"id": "doc-2"}][:top_k]

    metrics = evaluate_retriever(
        fake_retriever,
        [{"query": "sample", "expected_source": "doc-1"}],
        top_k=2,
    )
    assert metrics == {"queries": 1, "precision": 0.5, "recall": 1.0}
