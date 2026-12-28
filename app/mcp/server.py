"""MCP server exposing fictional enterprise search tools over stdio."""
import os

from mcp.server.fastmcp import FastMCP

from app.mcp.tools import (
    retrieve_employee_policy,
    search_enterprise_documents,
    search_support_tickets,
)
from app.observability import (
    parent_span_id_var,
    request_id_var,
    span_id_var,
    trace_id_var,
    configure_logging,
    trace_span,
)


def _traced_call(operation: str, function, query: str):
    with trace_span("mcp.server", operation):
        return function(query)


mcp = FastMCP("enterprise-workflow-demo")


@mcp.tool()
def search_documents(query: str) -> list[dict[str, str]]:
    """Search the synthetic enterprise document collection."""
    return _traced_call("server.search_documents", search_enterprise_documents, query)


@mcp.tool()
def get_employee_policy(query: str) -> list[dict[str, str]]:
    """Retrieve matching synthetic employee policy records."""
    return _traced_call("server.get_employee_policy", retrieve_employee_policy, query)


@mcp.tool()
def search_tickets(query: str) -> list[dict[str, str]]:
    """Search synthetic IT support tickets."""
    return _traced_call("server.search_tickets", search_support_tickets, query)


if __name__ == "__main__":
    configure_logging(os.getenv("LOG_LEVEL", "INFO"))
    request_id_var.set(os.getenv("AGENT_REQUEST_ID", "-"))
    trace_id_var.set(os.getenv("AGENT_TRACE_ID", "-"))
    parent_id = os.getenv("AGENT_PARENT_SPAN_ID", "-")
    span_id_var.set(parent_id)
    parent_span_id_var.set(parent_id)
    mcp.run(transport="stdio")
