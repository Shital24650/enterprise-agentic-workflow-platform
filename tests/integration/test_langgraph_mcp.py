"""LangGraph -> MCP integration and recovery tests."""
from app.agents import nodes
from app.agents.graph import run_workflow


def test_langgraph_executes_tool_through_real_mcp_process() -> None:
    result = run_workflow(
        "What is the remote work policy?",
        enable_rag=False,
        enable_mcp=True,
    )
    assert result["status"] == "completed"
    assert result["result"]["execution_mode"] == "mcp"
    assert "POL-002" in result["sources"]


def test_langgraph_recovers_to_local_tools_after_mcp_unavailable(monkeypatch) -> None:
    async def unavailable(*args, **kwargs):
        raise ConnectionError("synthetic MCP server unavailable")

    monkeypatch.setattr(nodes, "discover_tools_and_call", unavailable)
    result = run_workflow(
        "What is the remote work policy?",
        enable_rag=False,
        enable_mcp=True,
    )
    assert result["status"] == "completed"
    assert result["attempts"] == 2
    assert result["result"]["execution_mode"] == "local_fallback"
    assert "POL-002" in result["sources"]
    assert sum("MCP invocation failed" in item for item in result["errors"]) == 2


def test_graph_supports_explicit_offline_local_mode() -> None:
    result = run_workflow(
        "What is the remote work policy?",
        enable_rag=False,
        enable_mcp=False,
    )
    assert result["status"] == "completed"
    assert result["result"]["execution_mode"] == "local"
