"""Authenticated workflow API routes."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.agents.graph import run_workflow
from app.api.auth import bearer_scheme, require_demo_bearer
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
    status: str


@router.post("/workflow", response_model=WorkflowResponse)
def execute_workflow(
    request: WorkflowRequest,
    _principal: Annotated[dict[str, str], Depends(require_demo_bearer, use_cache=True)],
    _credentials: Annotated[object, Depends(bearer_scheme)],
) -> dict[str, object]:
    """Run a single synthetic-data workflow request."""
    state = run_workflow(request.query, max_steps=get_settings().max_agent_steps)
    if state.get("result") is None:
        return {
            "request_id": state["request_id"],
            "intent": "",
            "tool": "",
            "answer": state.get("answer", ""),
            "sources": [],
            "mode": "deterministic_mock",
            "status": state["status"],
        }
    return state["result"]
