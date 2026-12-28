"""Tests for the synthetic tool layer and MCP exposure contract."""
from app.mcp.server import get_employee_policy, search_documents, search_tickets
from app.mcp.tools import TOOL_REGISTRY


def test_document_search_returns_synthetic_document() -> None:
    results = search_documents("incident security")
    assert results
    assert results[0]["id"] == "DOC-003"


def test_policy_tool_returns_policy() -> None:
    results = get_employee_policy("annual leave")
    assert results
    assert results[0]["id"] == "POL-001"


def test_ticket_tool_returns_support_ticket() -> None:
    results = search_tickets("VPN authentication")
    assert results
    assert results[0]["id"] == "TCK-1001"


def test_tool_registry_is_explicit_allowlist() -> None:
    assert set(TOOL_REGISTRY) == {
        "search_enterprise_documents",
        "retrieve_employee_policy",
        "search_support_tickets",
    }


def test_tools_reject_empty_and_oversized_queries() -> None:
    import pytest

    with pytest.raises(ValueError):
        TOOL_REGISTRY["search_enterprise_documents"]("")
    with pytest.raises(ValueError):
        TOOL_REGISTRY["search_support_tickets"]("x" * 2001)


def test_tools_reject_unsafe_result_limits() -> None:
    import pytest

    with pytest.raises(ValueError):
        TOOL_REGISTRY["retrieve_employee_policy"]("leave", limit=100)
