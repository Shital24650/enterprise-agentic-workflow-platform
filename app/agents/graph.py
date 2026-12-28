"""LangGraph workflow assembly and safe invocation helper."""
from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    classify_intent,
    generate_answer,
    invoke_tool,
    retrieve_ontology,
    retrieve_rag,
    route_after_classification,
    route_after_ontology,
    route_after_rag,
    route_after_tool,
    route_after_validation,
    validate_request,
)
from app.agents.state import WorkflowState
from app.observability import request_id_var, trace_span


def _traced_node(name: str, node: Callable[[WorkflowState], dict[str, object]]):
    """Wrap a LangGraph node without changing its state contract."""
    def invoke(state: WorkflowState) -> dict[str, object]:
        with trace_span("langgraph.node", name):
            return node(state)
    return invoke


def build_workflow():
    """Build RAG-first workflow with MCP execution and deterministic fallback."""
    graph = StateGraph(WorkflowState)
    graph.add_node("validate", _traced_node("validate", validate_request))
    graph.add_node("classify", _traced_node("classify", classify_intent))
    graph.add_node("retrieve_rag", _traced_node("retrieve_rag", retrieve_rag))
    graph.add_node("retrieve_ontology", _traced_node("retrieve_ontology", retrieve_ontology))
    graph.add_node("invoke_tool", _traced_node("invoke_tool", invoke_tool))
    graph.add_node("answer", _traced_node("answer", generate_answer))
    graph.add_edge(START, "validate")
    graph.add_conditional_edges(
        "validate", route_after_validation, {"classify": "classify", "end": END}
    )
    graph.add_conditional_edges(
        "classify",
        route_after_classification,
        {
            "rag": "retrieve_rag",
            "tool": "invoke_tool",
            "ontology": "retrieve_ontology",
            "end": END,
        },
    )
    graph.add_conditional_edges(
        "retrieve_rag", route_after_rag, {"answer": "answer", "tool": "invoke_tool", "end": END}
    )
    graph.add_conditional_edges(
        "retrieve_ontology", route_after_ontology, {"answer": "answer", "end": END}
    )
    graph.add_conditional_edges(
        "invoke_tool", route_after_tool, {"retry": "invoke_tool", "answer": "answer", "end": END}
    )
    graph.add_edge("answer", END)
    return graph.compile()


workflow = build_workflow()


def run_workflow(
    query: str,
    *,
    request_id: str | None = None,
    max_steps: int = 8,
    enable_rag: bool = True,
    enable_mcp: bool = True,
) -> WorkflowState:
    """Run one request with a recursion guard and selectable local fallback mode."""
    if not 1 <= max_steps <= 20:
        raise ValueError("max_steps must be between 1 and 20")
    initial: WorkflowState = {
        "request_id": request_id or str(uuid4()),
        "query": query,
        "intent": "",
        "selected_tool": "",
        "context": "",
        "answer": "",
        "status": "pending",
        "steps": 0,
        "errors": [],
        "sources": [],
        "attempts": 0,
        "max_steps": max_steps,
        "rag_enabled": enable_rag,
        "mcp_enabled": enable_mcp,
    }
    request_token = request_id_var.set(initial["request_id"])
    try:
        with trace_span("langgraph", "workflow.execute"):
            return workflow.invoke(initial, config={"recursion_limit": max(10, max_steps * 2)})
    finally:
        request_id_var.reset(request_token)
