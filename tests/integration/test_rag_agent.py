"""End-to-end Chroma -> LangGraph -> grounded response integration tests."""
import hashlib
import re

from app.agents import nodes
from app.agents.graph import run_workflow
from app.evaluation.retrieval import evaluate_retriever
from app.rag.pipeline import RAGPipeline
from app.rag.store import ChromaDocumentStore


class TokenHashEmbedding:
    """Stable, offline token hashing for integration tests; not a production model."""

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * 128
            for token in re.findall(r"[a-z0-9]+", text.lower()):
                index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % 128
                vector[index] += 1.0
            norm = sum(value * value for value in vector) ** 0.5 or 1.0
            vectors.append([value / norm for value in vector])
        return vectors


def make_pipeline(tmp_path) -> RAGPipeline:
    store = ChromaDocumentStore(
        persist_dir=tmp_path / "rag-chroma",
        collection_name="agent_rag_test",
        embedding_function=TokenHashEmbedding(),
    )
    pipeline = RAGPipeline(store=store)
    files = []
    fixtures = {
        "remote_work.md": "Remote work policy allows two days per week with manager approval.",
        "annual_leave.md": "Annual leave policy requires manager approval before leave begins.",
        "incident_response.md": (
            "Security incident response requires immediate reporting and evidence preservation."
        ),
    }
    for name, text in fixtures.items():
        source = tmp_path / name
        source.write_text(text, encoding="utf-8")
        files.append(source)
    assert pipeline.ingest(files) == 3
    return pipeline


def test_request_retrieves_chroma_evidence_and_generates_grounded_answer(
    tmp_path, monkeypatch
) -> None:
    pipeline = make_pipeline(tmp_path)
    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: pipeline)

    result = run_workflow("What does the remote work policy allow?")
    assert result["status"] == "completed"
    assert result["selected_tool"] == "chroma_rag_retrieval"
    assert result["sources"] == ["remote_work-0000"]
    assert "two days per week" in result["context"]
    assert "two days per week" in result["answer"]


def test_rag_precision_and_recall_against_labeled_fixture_sources(tmp_path) -> None:
    pipeline = make_pipeline(tmp_path)
    cases = [
        {"query": "remote work policy", "expected_source": "remote_work-0000"},
        {"query": "annual leave policy", "expected_source": "annual_leave-0000"},
        {"query": "security incident response", "expected_source": "incident_response-0000"},
    ]
    metrics = evaluate_retriever(
        lambda query, top_k: pipeline.search(query, top_k=top_k),
        cases,
        top_k=1,
    )
    assert metrics["queries"] == 3
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    print("RAG_RETRIEVAL_METRICS", metrics)
