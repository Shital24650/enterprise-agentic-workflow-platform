"""Unit and workflow tests for the deterministic agent graph."""
from app.agents.graph import run_workflow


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
