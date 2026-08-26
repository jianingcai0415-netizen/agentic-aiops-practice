"""FastAPI application factory for the production-style Week12 RCA service."""

from __future__ import annotations

from fastapi import FastAPI

from ..agent import RCAService
from ..config import Settings, load_settings
from ..observability.middleware import request_observability_middleware
from .routes.analysis import router as analysis_router
from .routes.health import router as health_router


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an API app with injected settings, which keeps API tests deterministic."""

    active_settings = settings or load_settings()
    app = FastAPI(
        title="Agentic AIOps RCA API",
        description="Evidence-first RCA demo using metrics, logs, topology, deployments, and historical incidents.",
        version="2.0.0",
    )
    app.state.settings = active_settings
    app.state.rca_service = RCAService(active_settings)
    app.state.analysis_status = {}
    app.middleware("http")(request_observability_middleware)
    app.include_router(health_router)
    app.include_router(analysis_router)
    return app


app = create_app()
