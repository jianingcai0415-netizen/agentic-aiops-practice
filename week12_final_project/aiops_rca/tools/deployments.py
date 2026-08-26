"""Local CI/CD release-record adapter."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .json_store import JsonEvidenceStore
from .base import RetryPolicy, ToolResult, execute_with_retry


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)


class DeploymentTool:
    def __init__(self, store: JsonEvidenceStore, max_retries: int = 1) -> None:
        self.store = store
        self.max_retries = max_retries

    def query(self, service: str, start: datetime, end: datetime, alert_time: datetime) -> dict[str, Any]:
        deployments = []
        for record in self.store.read("deployments.json"):
            completed_at = _parse_timestamp(record["deploy_end_time"])
            if record.get("service") != service or not start <= completed_at <= end:
                continue
            minutes_before_alert = round((alert_time - completed_at).total_seconds() / 60, 2)
            deployments.append(
                {
                    **record,
                    "minutes_before_alert": minutes_before_alert,
                    "causality_hint": "high" if 0 <= minutes_before_alert <= 30 else "medium",
                }
            )
        return {"status": "ok", "service": service, "deployments": deployments}

    def execute(
        self, service: str, start: datetime, end: datetime, alert_time: datetime
    ) -> ToolResult[dict[str, Any]]:
        result = execute_with_retry(
            lambda: self.query(service, start, end, alert_time),
            source=f"deployments:{service}",
            policy=RetryPolicy(max_retries=self.max_retries),
        )
        if result.data:
            result.record_count = len(result.data.get("deployments", []))
        return result
