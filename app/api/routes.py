"""Authenticated workflow API routes."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.agents.graph import run_workflow
from app.api.auth import require_principal
from app.config import get_settings

router = APIRouter(prefix="/api/v1", tags=["workflow"])


class WorkflowRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)


class WorkflowResponse(BaseModel):
    request_id: str
    intent: str
    tool: str
    answer: str
    sources: list[str]
    mode: str
    execution_mode: str = "unknown"
    status: str


@router.post("/workflow", response_model=WorkflowResponse)
def execute_workflow(
    payload: WorkflowRequest,
    request: Request,
    _principal: Annotated[dict[str, str], Depends(require_principal)],
) -> dict[str, object]:
    """Run one synthetic-data workflow request."""
    state = run_workflow(
        payload.query,
        request_id=getattr(request.state, "request_id", None),
        max_steps=get_settings().max_agent_steps,
        enable_mcp=get_settings().mcp_enabled,
    )
    if state.get("result") is None:
        return {
            "request_id": state["request_id"],
            "intent": "",
            "tool": "",
            "answer": state.get("answer", ""),
            "sources": [],
            "mode": "deterministic_mock",
            "execution_mode": state.get("execution_mode", "unknown"),
            "status": state["status"],
        }
    return state["result"]
