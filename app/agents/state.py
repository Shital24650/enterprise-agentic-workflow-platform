"""Typed shared state for the enterprise workflow graph."""
from typing import NotRequired, TypedDict


class WorkflowState(TypedDict):
    """State passed between LangGraph nodes."""

    request_id: str
    query: str
    intent: str
    selected_tool: str
    context: str
    answer: str
    status: str
    steps: int
    errors: list[str]
    sources: NotRequired[list[str]]
    attempts: NotRequired[int]
    max_steps: NotRequired[int]
    result: NotRequired[dict[str, object]]
    rag_documents: NotRequired[list[dict[str, object]]]
    rag_enabled: NotRequired[bool]
    mcp_enabled: NotRequired[bool]
    execution_mode: NotRequired[str]
