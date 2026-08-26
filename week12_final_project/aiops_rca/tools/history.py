"""Local historical-incident adapter; later replace with the Week 10 RAG retriever."""

from __future__ import annotations

from typing import Any

from .json_store import JsonEvidenceStore
from .base import RetryPolicy, ToolResult, execute_with_retry


class HistoryTool:
    def __init__(self, store: JsonEvidenceStore, max_retries: int = 1) -> None:
        self.store = store
        self.max_retries = max_retries

    def query(self, services: list[str], limit: int = 3) -> list[dict[str, Any]]:
        wanted = set(services)
        matched = [case for case in self.store.read("history_cases.json") if wanted.intersection(case.get("services", []))]
        return matched[:limit]

    def execute(self, services: list[str], limit: int = 3) -> ToolResult[list[dict[str, Any]]]:
        return execute_with_retry(
            lambda: self.query(services, limit),
            source="history",
            policy=RetryPolicy(max_retries=self.max_retries),
        )
