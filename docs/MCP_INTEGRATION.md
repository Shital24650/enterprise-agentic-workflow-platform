# MCP integration guide

## What is implemented

The local MCP server in `app.mcp.server` exposes three tools over the MCP Python SDK stdio transport:

- `search_documents(query)`
- `get_employee_policy(query)`
- `search_tickets(query)`

The tools call deterministic search functions over synthetic fixtures in `app.mcp.tools`. They do not call Jira, ServiceNow, SharePoint, Workday, or any other enterprise service.

## Run the server

From the repository root, install the project and run:

```bash
python -m app.mcp.server
```

The server uses stdio, so its protocol messages are not intended to be typed into the terminal interactively.

## Client behavior

`app.mcp.client.discover_tools_and_call` starts the local server as a subprocess, initializes an MCP client session, discovers the server's advertised tools, verifies the requested tool against a client-side allowlist, and invokes it.

Example from an async Python context:

```python
import asyncio
from app.mcp.client import discover_tools_and_call

result = asyncio.run(discover_tools_and_call("search_documents", "security incident"))
print(result)
```

## LangGraph integration and deterministic fallback

The graph's tool node invokes the MCP client using the mapped tool name. The node validates record IDs and text before building answer context. MCP failures are classified without logging query contents, retried once, and then handled through the local fixture registry. The fallback keeps local development and recovery deterministic; `run_workflow(..., enable_mcp=False)` explicitly bypasses MCP for offline evaluation. `tests/integration/test_langgraph_mcp.py` starts the real stdio server process through the MCP SDK and asserts that the graph result records `execution_mode=mcp`; separate tests simulate an unavailable server and assert fallback after the bounded retry.

## Security notes

- Only three named tools are exposed.
- Query length and empty input are validated by both the client and synthetic tool functions.
- The client checks the discovered JSON input schema before invoking the tool.
- A configurable hard timeout covers server startup, initialization, discovery and invocation; timed-out operations raise a clear timeout error.
- No arbitrary shell command, filesystem path, URL, or Python expression is accepted from a user.
- stdio subprocess launch uses the current Python interpreter and a fixed module argument.
- The MCP server is a local stdio fixture server; no remote MCP endpoint or real enterprise connector is configured. Production deployments must add authenticated transport, authorization scopes, audit logging, rate limits, and tenant isolation.
