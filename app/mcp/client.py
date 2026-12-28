"""MCP stdio client that discovers tools before invoking an allowlisted tool."""
from __future__ import annotations

import sys
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CLIENT_TOOL_ALLOWLIST = {"search_documents", "get_employee_policy", "search_tickets"}


async def discover_tools_and_call(tool_name: str, query: str) -> dict[str, Any]:
    """Start the local demo MCP server, discover tools, then call one by name.

    The subprocess runs this repository's synthetic-data MCP server only.
    """
    if tool_name not in CLIENT_TOOL_ALLOWLIST:
        raise ValueError("requested MCP tool is not allowlisted")
    if not query.strip() or len(query) > 2000:
        raise ValueError("query must contain 1 to 2000 characters")

    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        env=None,
    )
    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            discovered = await session.list_tools()
            available = {tool.name for tool in discovered.tools}
            if tool_name not in available:
                raise RuntimeError(f"MCP server did not expose required tool: {tool_name}")
            result = await session.call_tool(tool_name, arguments={"query": query})
            return {
                "tool": tool_name,
                "is_error": result.isError,
                "content": [
                    item.model_dump() if hasattr(item, "model_dump") else str(item)
                    for item in result.content
                ],
            }
