"""End-to-end MCP stdio client/server discovery test."""
import asyncio

from app.mcp.client import discover_tools_and_call


def test_mcp_client_discovers_and_calls_local_server() -> None:
    result = asyncio.run(
        discover_tools_and_call("search_documents", "remote work standard")
    )
    assert result["tool"] == "search_documents"
    assert result["is_error"] is False
    assert result["content"]
