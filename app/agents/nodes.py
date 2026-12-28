"""Workflow nodes with RAG-first retrieval and MCP-first tool execution."""
from __future__ import annotations

import asyncio
import time
from functools import lru_cache
from typing import Any

from app.agents.state import WorkflowState
from app.config import get_settings
from app.knowledge_graph.graph import (
    build_enterprise_graph,
    employees_by_department,
    policies_for_department,
)
from app.llm.factory import get_llm
from app.mcp.client import discover_tools_and_call
from app.mcp.tools import TOOL_REGISTRY
from app.observability import trace_span
from app.rag.pipeline import RAGPipeline

TOOL_BY_INTENT = {
    "document_search": "search_enterprise_documents",
    "policy_lookup": "retrieve_employee_policy",
    "ticket_search": "search_support_tickets",
    "ontology_lookup": "rdf_sparql_lookup",
}
MCP_TOOL_BY_LOCAL = {
    "search_enterprise_documents": "search_documents",
    "retrieve_employee_policy": "get_employee_policy",
    "search_support_tickets": "search_tickets",
}
RAG_DISTANCE_THRESHOLD = 0.70
MAX_MCP_ATTEMPTS = 2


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
    if any(word in query for word in ("department", "team", "employees in")):
        intent = "ontology_lookup"
    elif any(word in query for word in ("ticket", "vpn", "laptop", "support", "error")):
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
    if state["intent"] == "ontology_lookup":
        return "ontology"
    if state["intent"] == "ticket_search" or not state.get("rag_enabled", True):
        return "tool"
    return "rag"


def retrieve_rag(state: WorkflowState) -> dict[str, object]:
    """Retrieve Chroma evidence; on no match/error, allow the tool fallback."""
    next_step = state["steps"] + 1
    if next_step > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": next_step,
        }
    with trace_span("rag", "retrieve"):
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



def retrieve_ontology(state: WorkflowState) -> dict[str, object]:
    """Resolve department facts with RDF/SPARQL, validating returned facts."""
    steps = state["steps"] + 1
    if steps > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": steps,
        }
    departments = {
        "engineering": ("Engineering", "engineering"),
        "support": ("IT Support", "support"),
        "people operations": ("People Operations", "people-operations"),
    }
    query = state["query"].lower()
    selected = next(
        ((label, slug) for key, (label, slug) in departments.items() if key in query),
        None,
    )
    if selected is None:
        return {
            "status": "ontology_empty",
            "selected_tool": "rdf_sparql_lookup",
            "execution_mode": "rdf_sparql",
            "context": "",
            "sources": [],
            "steps": steps,
        }
    label, slug = selected
    with trace_span("knowledge_graph", "sparql.query"):
        try:
            graph = build_enterprise_graph()
            if len(graph) == 0:
                raise ValueError("ontology graph is empty")
            employees = employees_by_department(graph, label)
            policies = policies_for_department(graph, label)
            if any(
                not isinstance(row.get("employee"), str)
                or not row["employee"].strip()
                or not isinstance(row.get("department"), str)
                or not row["department"].strip()
                for row in employees
            ) or any(not isinstance(policy, str) or not policy.strip() for policy in policies):
                raise ValueError("ontology query returned malformed facts")
            facts = [
                f"Employee {row['employee']} belongs to {row['department']}."
                for row in employees
            ]
            facts.extend(f"{label} is governed by {policy}." for policy in policies)
            return {
                "status": "ontology_found" if facts else "ontology_empty",
                "selected_tool": "rdf_sparql_lookup",
                "execution_mode": "rdf_sparql",
                "context": "\\n".join(facts),
                "sources": [f"rdf:department:{slug}"] if facts else [],
                "steps": steps,
            }
        except Exception as exc:
            return {
                "status": "ontology_error",
                "selected_tool": "rdf_sparql_lookup",
                "execution_mode": "rdf_sparql",
                "errors": state["errors"] + [f"{type(exc).__name__}: ontology lookup failed"],
                "steps": steps,
            }


def route_after_ontology(state: WorkflowState) -> str:
    return "end" if state["status"] in {"failed", "ontology_error"} else "answer"


def _local_records(tool_name: str, query: str) -> list[dict[str, Any]]:
    tool = TOOL_REGISTRY.get(tool_name)
    if tool is None:
        raise ValueError("tool is not allowlisted")
    records = tool(query)
    if not isinstance(records, list) or any(
        not isinstance(record, dict)
        or not isinstance(record.get("id"), str)
        or not isinstance(record.get("text"), str)
        for record in records
    ):
        raise ValueError("local tool returned malformed records")
    return records


def _records_to_context(records: list[dict[str, Any]]) -> tuple[str, list[str]]:
    context = "\n".join(
        f"[{record['id']}] "
        f"{record.get('title', record.get('name', 'Record'))}: {record['text']}"
        for record in records
    )
    return context, [record["id"] for record in records]


def invoke_tool(state: WorkflowState) -> dict[str, object]:
    """Use MCP discovery/invocation; retry once, then use deterministic local fallback."""
    steps = state["steps"] + 1
    attempts = state.get("attempts", 0) + 1
    if steps > state.get("max_steps", 8):
        return {
            "status": "failed",
            "errors": state["errors"] + ["execution step limit reached"],
            "steps": steps,
            "attempts": attempts,
        }
    local_name = state["selected_tool"]
    if local_name not in TOOL_BY_INTENT.values():
        return {
            "status": "failed",
            "errors": state["errors"] + ["tool is not allowlisted"],
            "steps": steps,
            "attempts": attempts,
        }

    mcp_enabled = state.get("mcp_enabled", True)
    errors = list(state["errors"])
    if attempts > 1:
        time.sleep(min(0.1 * (2 ** (attempts - 2)), 0.5))
    if mcp_enabled:
        try:
            with trace_span("mcp", "workflow.tool.invoke"):
                result = asyncio.run(
                    discover_tools_and_call(
                        MCP_TOOL_BY_LOCAL[local_name],
                        state["query"],
                        timeout_seconds=get_settings().mcp_timeout_seconds,
                    )
                )
            records = result["records"]
            context, sources = _records_to_context(records)
            return {
                "context": context,
                "sources": sources,
                "status": "evidence_found" if records else "no_evidence",
                "steps": steps,
                "attempts": attempts,
                "execution_mode": "mcp",
                "result": {
                    "tool": local_name,
                    "count": len(records),
                    "records": records,
                    "execution_mode": "mcp",
                },
            }
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: MCP invocation failed")
            if attempts < MAX_MCP_ATTEMPTS:
                return {
                    "status": "tool_error",
                    "errors": errors,
                    "steps": steps,
                    "attempts": attempts,
                }

    # Deterministic fixture fallback is deliberately retained for offline/recovery mode.
    try:
        with trace_span("local_fallback", "tool.invoke"):
            records = _local_records(local_name, state["query"])
        context, sources = _records_to_context(records)
        return {
            "context": context,
            "sources": sources,
            "status": "evidence_found" if records else "no_evidence",
            "steps": steps,
            "attempts": attempts,
            "errors": errors,
            "execution_mode": "local_fallback" if mcp_enabled else "local",
            "result": {
                "tool": local_name,
                "count": len(records),
                "records": records,
                "execution_mode": "local_fallback" if mcp_enabled else "local",
            },
        }
    except Exception as exc:
        errors.append(f"{type(exc).__name__}: local tool invocation failed")
        if not mcp_enabled and attempts < MAX_MCP_ATTEMPTS:
            return {
                "status": "tool_error",
                "errors": errors,
                "steps": steps,
                "attempts": attempts,
                "execution_mode": "local",
            }
        return {
            "status": "failed",
            "errors": errors,
            "steps": steps,
            "attempts": attempts,
            "execution_mode": "local_fallback" if mcp_enabled else "local",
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
            "execution_mode": state.get("execution_mode", "rag"),
            "status": status,
        },
    }


def route_after_validation(state: WorkflowState) -> str:
    return "classify" if state["status"] == "running" else "end"


def route_after_tool(state: WorkflowState) -> str:
    if state["status"] == "tool_error":
        return "retry" if state.get("attempts", 0) < MAX_MCP_ATTEMPTS else "end"
    if state["status"] == "failed":
        return "end"
    return "answer"
