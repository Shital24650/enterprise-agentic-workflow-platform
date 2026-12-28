"""MCP server exposing fictional enterprise search tools over stdio."""
from mcp.server.fastmcp import FastMCP

from app.mcp.tools import (
    retrieve_employee_policy,
    search_enterprise_documents,
    search_support_tickets,
)

mcp = FastMCP("enterprise-workflow-demo")


@mcp.tool()
def search_documents(query: str) -> list[dict[str, str]]:
    """Search the synthetic enterprise document collection."""
    return search_enterprise_documents(query)


@mcp.tool()
def get_employee_policy(query: str) -> list[dict[str, str]]:
    """Retrieve matching synthetic employee policy records."""
    return retrieve_employee_policy(query)


@mcp.tool()
def search_tickets(query: str) -> list[dict[str, str]]:
    """Search synthetic IT support tickets."""
    return search_support_tickets(query)


if __name__ == "__main__":
    mcp.run(transport="stdio")
