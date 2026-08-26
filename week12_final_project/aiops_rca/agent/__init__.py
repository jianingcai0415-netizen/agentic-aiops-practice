"""Evidence orchestration and explainable RCA rule evaluation."""

from __future__ import annotations

from typing import Any

from ..config import Settings, load_settings
from ..models import Alert
from .service import RCAService


def analyze_alert(alert: dict[str, Any], settings: Settings | None = None) -> dict[str, Any]:
    """Backward-compatible dictionary entry point retained for older CLI examples."""

    service = RCAService(settings or load_settings())
    return service.analyze(Alert.model_validate(alert)).model_dump(mode="json")


def collect_evidence(alert: dict[str, Any], settings: Settings | None = None) -> dict[str, Any]:
    service = RCAService(settings or load_settings())
    return service.orchestrator.collect(Alert.model_validate(alert))


__all__ = ["RCAService", "analyze_alert", "collect_evidence"]
