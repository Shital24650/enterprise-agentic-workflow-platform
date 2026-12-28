"""Unit and workflow tests for the deterministic agent graph."""
import pytest

from app.agents import nodes
from app.agents.graph import run_workflow


@pytest.fixture(autouse=True)
def isolate_default_rag_index(monkeypatch):
    """Keep tool-routing tests independent of a developer's persistent Chroma index."""

    class EmptyRAG:
        def search(self, query: str, *, top_k: int = 4):
            return []

    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: EmptyRAG())


def test_policy_query_selects_policy_tool_and_returns_evidence() -> None:
    result = run_workflow("What is the remote work policy?")
    assert result["selected_tool"] == "retrieve_employee_policy"
    assert result["status"] == "completed"
    assert "POL-002" in result["sources"]
    assert result["result"]["mode"] == "deterministic_mock"


def test_ticket_query_selects_ticket_tool() -> None:
    result = run_workflow("Find support ticket about VPN authentication error")
    assert result["selected_tool"] == "search_support_tickets"
    assert result["status"] == "completed"
    assert "TCK-1001" in result["sources"]


def test_empty_query_is_rejected_before_tool_execution() -> None:
    result = run_workflow("   ")
    assert result["status"] == "invalid"
    assert result["selected_tool"] == ""
    assert result["errors"] == ["query must not be empty"]


def test_unmatched_query_returns_no_evidence_without_fabrication() -> None:
    result = run_workflow("Tell me about a fictional moon colony")
    assert result["status"] == "completed_without_evidence"
    assert result["sources"] == []
    assert "could not find supporting" in result["answer"]


def test_langgraph_retrieves_chroma_context_before_answer(monkeypatch) -> None:
    from app.agents import nodes

    class FakeRAG:
        def search(self, query: str, *, top_k: int = 4):
            assert query == "What does our remote work policy say?"
            return [
                {
                    "id": "rag-doc-17",
                    "source": "remote_work.md",
                    "text": "Remote work is allowed two days weekly with manager approval.",
                    "distance": 0.12,
                }
            ]

    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: FakeRAG())
    result = run_workflow("What does our remote work policy say?")
    assert result["status"] == "completed"
    assert result["selected_tool"] == "chroma_rag_retrieval"
    assert result["sources"] == ["rag-doc-17"]
    assert "Remote work is allowed two days weekly" in result["context"]
    assert "rag-doc-17" in result["answer"]


def test_rag_no_match_falls_back_to_allowlisted_policy_tool(monkeypatch) -> None:
    from app.agents import nodes

    class EmptyRAG:
        def search(self, query: str, *, top_k: int = 4):
            return []

    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: EmptyRAG())
    result = run_workflow("What is the remote work policy?")
    assert result["status"] == "completed"
    assert result["selected_tool"] == "retrieve_employee_policy"
    assert "POL-002" in result["sources"]


def test_rag_failure_falls_back_to_allowlisted_tool(monkeypatch) -> None:
    from app.agents import nodes

    class BrokenRAG:
        def search(self, query: str, *, top_k: int = 4):
            raise RuntimeError("fixture store unavailable")

    monkeypatch.setattr(nodes, "get_rag_pipeline", lambda: BrokenRAG())
    result = run_workflow("What is the remote work policy?")
    assert result["status"] == "completed"
    assert "POL-002" in result["sources"]
    assert any("RAG retrieval failed" in error for error in result["errors"])
