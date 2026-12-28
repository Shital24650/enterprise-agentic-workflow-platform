"""End-to-end MCP stdio client/server discovery and failure tests."""
import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from app.mcp import client
from app.mcp.client import discover_tools_and_call


def test_mcp_client_discovers_and_calls_local_server() -> None:
    result = asyncio.run(discover_tools_and_call("search_documents", "remote work standard"))
    assert result["tool"] == "search_documents"
    assert result["is_error"] is False
    assert result["records"]
    assert all("id" in record and "text" in record for record in result["records"])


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


def test_mcp_client_times_out_during_tool_invocation(monkeypatch) -> None:
    async def slow_call_tool(self, name, arguments=None, **kwargs):
        await asyncio.sleep(3.2)

    monkeypatch.setattr(client.ClientSession, "call_tool", slow_call_tool)
    with pytest.raises(TimeoutError, match="MCP operation exceeded"):
        asyncio.run(
            discover_tools_and_call("search_documents", "remote work", timeout_seconds=3.0)
        )


def test_mcp_client_rejects_malformed_tool_response() -> None:
    malformed = SimpleNamespace(
        isError=False,
        structuredContent=None,
        content=[SimpleNamespace(text="not-json")],
    )
    with pytest.raises(ValueError, match="structured record list"):
        client._validated_records(malformed)


def test_mcp_client_reports_server_unavailable(monkeypatch) -> None:
    @asynccontextmanager
    async def unavailable(*args, **kwargs):
        raise OSError("synthetic MCP process unavailable")
        yield

    monkeypatch.setattr(client, "stdio_client", unavailable)
    with pytest.raises(OSError, match="unavailable"):
        asyncio.run(discover_tools_and_call("search_documents", "remote work"))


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
                return await session.call_tool("search_documents", arguments={"query": ""})

    result = asyncio.run(invoke_invalid_query())
    assert result.isError is True
