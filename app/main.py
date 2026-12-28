"""FastAPI application entry point and operational endpoints."""
from __future__ import annotations

import re
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agents.nodes import get_rag_pipeline
from app.api.oauth import router as oauth_router
from app.api.routes import router
from app.config import get_settings
from app.observability import (
    configure_logging,
    configure_otel,
    logger,
    metrics,
    request_id_var,
    trace_id_var,
)

settings = get_settings()
configure_logging(settings.log_level)
configure_otel(settings.otel_enabled, settings.otel_otlp_endpoint, settings.otel_service_name)
app = FastAPI(title=settings.app_name, version="0.5.0")
app.include_router(router)
app.include_router(oauth_router)


@app.middleware("http")
async def operational_middleware(request: Request, call_next):
    """Attach correlation IDs and record request latency/status."""
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", supplied) else str(uuid4())
    supplied_trace = request.headers.get("X-Trace-ID", "")
    trace_id = (
        supplied_trace
        if re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", supplied_trace)
        else str(uuid4())
    )
    request.state.request_id = request_id
    request_token = request_id_var.set(request_id)
    trace_token = trace_id_var.set(trace_id)
    started = time.perf_counter()
    response = None
    try:
        response = await call_next(request)
        return response
    finally:
        elapsed = time.perf_counter() - started
        status = str(response.status_code) if response is not None else "500"
        route = getattr(request.scope.get("route"), "path", "unmatched")
        metrics.increment("http_requests_total", route=route, status=status, method=request.method)
        metrics.observe(
            "http_request_duration_seconds", elapsed, route=route, method=request.method
        )
        logger.info(
            "http.request.finished",
            extra={
                "event": "http.request.finished",
                "route": route,
                "duration_ms": round(elapsed * 1000, 3),
                "status": status,
            },
        )
        if response is not None:
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Trace-ID"] = trace_id
        request_id_var.reset(request_token)
        trace_id_var.reset(trace_token)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process liveness without touching downstream dependencies."""
    return {"status": "ok", "service": settings.app_name}


@app.get("/ready", tags=["system"])
def readiness():
    """Check that the local Chroma store can be opened and queried."""
    try:
        _ = get_rag_pipeline().has_documents
    except Exception:
        logger.exception("readiness.check.failed", extra={"event": "readiness.check.failed"})
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "checks": {"chroma": "error"}},
        )
    return {"status": "ready", "checks": {"chroma": "ok"}}


@app.get("/metrics", tags=["system"])
def operational_metrics() -> dict[str, object]:
    """Return process-local counters and bounded latency aggregates."""
    return metrics.snapshot()
