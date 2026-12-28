"""MCP stdio client with discovery, output validation and a hard timeout."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.observability import request_id_var, span_id_var, trace_id_var, trace_span

CLIENT_TOOL_ALLOWLIST = {"search_documents", "get_employee_policy", "search_tickets"}


def _validated_records(result: Any) -> list[dict[str, Any]]:
    """Extract and validate structured records from an MCP tool result."""
    if getattr(result, "isError", False):
        raise RuntimeError("MCP server reported a tool execution error")

    structured = getattr(result, "structuredContent", None)
    candidates: Any = structured
    if isinstance(candidates, dict):
        candidates = candidates.get("records", candidates.get("result", candidates))
    if not isinstance(candidates, list):
        candidates = None

    if candidates is None:
        for item in getattr(result, "content", []):
            raw = getattr(item, "text", None)
            if not isinstance(raw, str):
                continue
            try:
                decoded = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(decoded, dict):
                decoded = decoded.get("records", decoded.get("result"))
            if isinstance(decoded, list):
                candidates = decoded
                break

    if not isinstance(candidates, list):
        raise ValueError("MCP tool returned no valid structured record list")
    records: list[dict[str, Any]] = []
    for item in candidates:
        if not isinstance(item, dict):
            raise ValueError("MCP tool returned a malformed record")
        if not isinstance(item.get("id"), str) or not isinstance(item.get("text"), str):
            raise ValueError("MCP tool record must contain string id and text fields")
        records.append(item)
    return records


async def discover_tools_and_call(
    tool_name: str,
    query: str,
    *,
    timeout_seconds: float = 15.0,
) -> dict[str, Any]:
    """Start the local fixture server, discover tools and invoke a validated tool.

    The timeout includes process startup, initialization, discovery and invocation.
    Only synthetic fixture data is exposed by this local stdio server.
    """
    if not isinstance(tool_name, str) or tool_name not in CLIENT_TOOL_ALLOWLIST:
        raise ValueError("requested MCP tool is not allowlisted")
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        raise ValueError("query must contain 1 to 2000 characters")
    if not 0.1 <= timeout_seconds <= 60:
        raise ValueError("timeout_seconds must be between 0.1 and 60")

    child_env = {
        key: os.environ[key]
        for key in ("PATH", "PYTHONPATH", "SYSTEMROOT")
        if key in os.environ
    }
    child_env.update({
        "AGENT_REQUEST_ID": request_id_var.get(),
        "AGENT_TRACE_ID": trace_id_var.get(),
        "AGENT_PARENT_SPAN_ID": span_id_var.get(),
        "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
        "OTEL_ENABLED": os.getenv("OTEL_ENABLED", "false"),
        "OTEL_OTLP_ENDPOINT": os.getenv("OTEL_OTLP_ENDPOINT", ""),
        "OTEL_SERVICE_NAME": os.getenv("OTEL_SERVICE_NAME", "enterprise-agentic-workflow"),
    })
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        env=child_env,
    )
    with trace_span("mcp", "client.discover_and_call"):
        try:
            async with asyncio.timeout(timeout_seconds):
                async with stdio_client(server) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        discovered = await session.list_tools()
                        schemas = {tool.name: tool.inputSchema for tool in discovered.tools}
                        schema = schemas.get(tool_name)
                        if schema is None:
                            raise RuntimeError(
                                f"MCP server did not expose required tool: {tool_name}"
                            )
                        properties = schema.get("properties", {})
                        required = schema.get("required", [])
                        if (
                            properties.get("query", {}).get("type") != "string"
                            or "query" not in required
                        ):
                            raise RuntimeError("MCP tool query argument schema is not supported")
                        result = await session.call_tool(
                            tool_name,
                            arguments={"query": query.strip()},
                        )
                        records = _validated_records(result)
                        return {
                            "tool": tool_name,
                            "is_error": False,
                            "records": records,
                            "content": [
                                item.model_dump() if hasattr(item, "model_dump") else str(item)
                                for item in result.content
                            ],
                        }
        except TimeoutError as exc:
            raise TimeoutError(
                f"MCP operation exceeded {timeout_seconds:.1f}s timeout"
            ) from exc
