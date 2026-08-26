"""Local Metrics adapter; replace with a Prometheus client in production."""

from __future__ import annotations

from typing import Any

from ..config import Settings
from .json_store import JsonEvidenceStore
from .base import RetryPolicy, ToolResult, execute_with_retry


class MetricsTool:
    def __init__(self, store: JsonEvidenceStore, settings: Settings) -> None:
        self.store = store
        self.settings = settings

    def query(self, service: str) -> dict[str, Any]:
        summary = self.store.read("metrics.json").get(service)
        if summary is None:
            return {"status": "no_data", "service": service, "summary": {}, "signals": []}

        signals: list[str] = []
        if summary.get("error_rate", 0.0) >= self.settings.error_rate_threshold:
            signals.append("error_rate_breached")
        if summary.get("p95_latency_seconds", 0.0) >= self.settings.latency_threshold_seconds:
            signals.append("latency_breached")
        if summary.get("cpu_usage_percent", 0.0) >= 85.0:
            signals.append("cpu_saturation")
        if summary.get("memory_usage_percent", 0.0) >= 85.0:
            signals.append("memory_saturation")

        return {
            "status": "ok",
            "service": service,
            "summary": summary,
            "signals": signals or ["no_threshold_breach"],
        }

    def execute(self, service: str) -> ToolResult[dict[str, Any]]:
        return execute_with_retry(
            lambda: self.query(service),
            source=f"metrics:{service}",
            policy=RetryPolicy(max_retries=self.settings.tool_max_retries),
        )
