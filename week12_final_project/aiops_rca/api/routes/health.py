"""Liveness, readiness, and Prometheus exposition routes."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST

from ...models import HealthResponse, ReadinessResponse


router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="aiops_rca_api")


@router.get("/ready", response_model=ReadinessResponse)
def ready(request: Request) -> ReadinessResponse:
    settings = request.app.state.settings
    settings.validate_data_source()
    return ReadinessResponse(status="ready", service="aiops_rca_api", data_dir=str(settings.data_dir))


@router.get("/metrics", response_class=Response)
def metrics(request: Request) -> Response:
    return Response(content=request.app.state.rca_service.metrics.render(), media_type=CONTENT_TYPE_LATEST)
