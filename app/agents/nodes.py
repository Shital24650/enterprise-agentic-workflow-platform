"""Workflow nodes with RAG-first retrieval and allowlisted tool fallback."""
from __future__ import annotations

from functools import lru_cache

from app.agents.state import WorkflowState
from app.llm.factory import get_llm
from app.mcp.tools import TOOL_REGISTRY
from app.rag.pipeline import RAGPipeline

TOOL_BY_INTENT = {
    "document_search": "search_enterprise_documents",
    "policy_lookup": "retrieve_employee_policy",
    "ticket_search": "search_support_tickets",
}
RAG_DISTANCE_THRESHOLD = 0.70


@lru_cache(maxsize=1)
def get_rag_pipeline() -> RAGPipeline:
    """Create a shared local RAG pipeline; embedding weights load only if indexed."""
    return RAGPipeline()


def validate_request(state: WorkflowState) -> dict[str, object]:
    query = state["query"].strip()
    if not query:
        return {"status": "invalid", "errors": ["query must not be empty"], "steps": 1}
    if len(query) > 2000:
        return {
            "status": "invalid",
            "errors": ["query exceeds 2000 characters"],
            "steps": 1,
        }
    return {"query": query, "status": "running", "steps": 1}


def classify_intent(state: WorkflowState) -> dict[str, object]:
    next_step = state["steps"] + 1
    if next_step > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": next_step,
        }
    query = state["query"].lower()
    if any(word in query for word in ("ticket", "vpn", "laptop", "support", "error")):
        intent = "ticket_search"
    elif any(word in query for word in ("document", "playbook", "standard", "guide")):
        intent = "document_search"
    elif "work from home" in query or any(
        word in query
        for word in ("policy", "leave", "holiday", "remote", "expense", "reimburse")
    ):
        intent = "policy_lookup"
    else:
        intent = "document_search"
    return {
        "intent": intent,
        "selected_tool": TOOL_BY_INTENT[intent],
        "steps": next_step,
    }


def route_after_classification(state: WorkflowState) -> str:
    if state["status"] == "failed":
        return "end"
    if state["intent"] == "ticket_search" or not state.get("rag_enabled", True):
        return "tool"
    return "rag"


def retrieve_rag(state: WorkflowState) -> dict[str, object]:
    """Retrieve Chroma evidence; on no match/error, allow the synthetic tool fallback."""
    next_step = state["steps"] + 1
    if next_step > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": next_step,
        }
    try:
        documents = get_rag_pipeline().search(state["query"], top_k=4)
        relevant = [
            document
            for document in documents
            if float(document.get("distance", 1.0)) <= RAG_DISTANCE_THRESHOLD
        ]
        if not relevant:
            return {"status": "rag_empty", "rag_documents": [], "steps": next_step}
        context = "\n".join(
            f"[{item['id']} | {item.get('source', 'indexed document')}] {item['text']}"
            for item in relevant
        )
        source_ids = [str(item["id"]) for item in relevant]
        return {
            "status": "rag_found",
            "selected_tool": "chroma_rag_retrieval",
            "context": context,
            "sources": source_ids,
            "rag_documents": relevant,
            "steps": next_step,
        }
    except Exception as exc:
        return {
            "status": "rag_error",
            "errors": state["errors"] + [f"{type(exc).__name__}: RAG retrieval failed"],
            "rag_documents": [],
            "steps": next_step,
        }


def route_after_rag(state: WorkflowState) -> str:
    if state["status"] == "failed":
        return "end"
    return "answer" if state["status"] == "rag_found" else "tool"


def invoke_tool(state: WorkflowState) -> dict[str, object]:
    """Invoke only a known local tool; failures are captured for bounded retry."""
    steps = state["steps"] + 1
    attempts = state.get("attempts", 0) + 1
    if steps > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": steps,
            "attempts": attempts,
        }
    tool = TOOL_REGISTRY.get(state["selected_tool"])
    if tool is None:
        return {
            "status": "failed",
            "errors": state["errors"] + ["tool is not allowlisted"],
            "steps": steps,
            "attempts": attempts,
        }
    try:
        records = tool(state["query"])
        context = "\n".join(
            f"[{record['id']}] "
            f"{record.get('title', record.get('name', 'Record'))}: {record['text']}"
            for record in records
        )
        sources = [record["id"] for record in records]
        return {
            "context": context,
            "sources": sources,
            "status": "evidence_found" if records else "no_evidence",
            "steps": steps,
            "attempts": attempts,
            "result": {
                "tool": state["selected_tool"],
                "count": len(records),
                "records": records,
            },
        }
    except Exception as exc:
        error = f"{type(exc).__name__}: tool invocation failed"
        return {
            "status": "tool_error",
            "errors": state["errors"] + [error],
            "steps": steps,
            "attempts": attempts,
        }


def generate_answer(state: WorkflowState) -> dict[str, object]:
    next_step = state["steps"] + 1
    if next_step > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": next_step,
        }
    response = get_llm().generate(state["query"], state.get("context", ""))
    status = "completed" if state.get("context") else "completed_without_evidence"
    return {
        "answer": response.text,
        "status": status,
        "steps": next_step,
        "result": {
            "request_id": state["request_id"],
            "intent": state.get("intent", "unknown"),
            "tool": state.get("selected_tool", ""),
            "answer": response.text,
            "sources": state.get("sources", []),
            "mode": response.mode,
            "status": status,
        },
    }


def route_after_validation(state: WorkflowState) -> str:
    return "classify" if state["status"] == "running" else "end"


def route_after_tool(state: WorkflowState) -> str:
    if state["status"] == "tool_error":
        return "retry" if state.get("attempts", 0) < 2 else "end"
    if state["status"] == "failed":
        return "end"
    return "answer"
