"""HTTP request correlation, duration tracking, and bounded-cardinality metrics."""

from __future__ import annotations

from time import perf_counter
from uuid import uuid4

from fastapi import Request

from .json_logging import bind_log_context


async def request_observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or f"req-{uuid4().hex}"
    started = perf_counter()
    with bind_log_context(request_id=request_id):
        response = await call_next(request)
    route = request.scope.get("route")
    route_path = getattr(route, "path", "unmatched")
    request.app.state.rca_service.metrics.observe_http(
        request.method, route_path, response.status_code, perf_counter() - started
    )
    response.headers["X-Request-ID"] = request_id
    return response
