"""End-to-end MCP stdio client/server discovery and failure tests."""
import asyncio
from contextlib import asynccontextmanager

import pytest

from app.mcp import client
from app.mcp.client import discover_tools_and_call


def test_mcp_client_discovers_and_calls_local_server() -> None:
    result = asyncio.run(
        discover_tools_and_call("search_documents", "remote work standard")
    )
    assert result["tool"] == "search_documents"
    assert result["is_error"] is False
    assert result["content"]


@pytest.mark.parametrize(
    ("tool_name", "query"),
    [
        ("unknown_tool", "hello"),
        ("search_documents", ""),
        ("search_documents", "x" * 2001),
    ],
)
def test_mcp_client_rejects_invalid_arguments(tool_name: str, query: str) -> None:
    with pytest.raises(ValueError):
        asyncio.run(discover_tools_and_call(tool_name, query))


def test_mcp_client_rejects_invalid_timeout() -> None:
    with pytest.raises(ValueError, match="timeout_seconds"):
        asyncio.run(discover_tools_and_call("search_documents", "hello", timeout_seconds=0.01))


def test_mcp_client_times_out_during_server_start(monkeypatch) -> None:
    @asynccontextmanager
    async def slow_stdio_server(server_params):
        await asyncio.sleep(0.2)
        yield None, None

    monkeypatch.setattr(client, "stdio_client", slow_stdio_server)
    with pytest.raises(TimeoutError, match="MCP operation exceeded"):
        asyncio.run(
            discover_tools_and_call(
                "search_documents",
                "remote work",
                timeout_seconds=0.1,
            )
        )


def test_mcp_server_returns_tool_error_for_invalid_query() -> None:
    async def invoke_invalid_query():
        import sys

        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            env=None,
        )
        async with stdio_client(server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert "search_documents" in {tool.name for tool in tools.tools}
                return await session.call_tool(
                    "search_documents",
                    arguments={"query": ""},
                )

    result = asyncio.run(invoke_invalid_query())
    assert result.isError is True
