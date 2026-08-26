"""Local structured-log adapter with Top-N error aggregation."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from ..config import Settings
from .json_store import JsonEvidenceStore
from .base import RetryPolicy, ToolResult, execute_with_retry


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)


class LogTool:
    def __init__(self, store: JsonEvidenceStore, settings: Settings) -> None:
        self.store = store
        self.settings = settings

    def query(self, service: str, start: datetime, end: datetime) -> dict[str, Any]:
        rows = self.store.read("logs.json")
        matched = [
            row
            for row in rows
            if row.get("service") == service
            and row.get("level") == "ERROR"
            and start <= _parse_timestamp(row["timestamp"]) <= end
        ]
        counts = Counter(row.get("error_signature", "unknown_error") for row in matched)
        top_errors = []
        for signature, count in counts.most_common(self.settings.max_top_errors):
            sample = next(row for row in matched if row.get("error_signature") == signature)
            top_errors.append({"error_signature": signature, "count": count, "sample_log": sample})
        return {"status": "ok", "service": service, "matched_count": len(matched), "top_errors": top_errors}

    def execute(self, service: str, start: datetime, end: datetime) -> ToolResult[dict[str, Any]]:
        result = execute_with_retry(
            lambda: self.query(service, start, end),
            source=f"logs:{service}",
            policy=RetryPolicy(max_retries=self.settings.tool_max_retries),
        )
        if result.data:
            result.record_count = int(result.data.get("matched_count", 0))
            result.truncated = result.record_count > self.settings.max_top_errors
        return result
