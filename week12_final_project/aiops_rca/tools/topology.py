"""Local service-topology adapter for downstream fault propagation analysis."""

from __future__ import annotations

from typing import Any

from .json_store import JsonEvidenceStore
from .base import RetryPolicy, ToolResult, execute_with_retry


class TopologyTool:
    def __init__(self, store: JsonEvidenceStore, max_retries: int = 1) -> None:
        self.store = store
        self.max_retries = max_retries

    def describe(self, service: str) -> dict[str, Any]:
        graph = self.store.read("topology.json")
        node = graph.get(service, {})
        return {
            "service": service,
            "downstream_dependencies": list(node.get("downstream_dependencies", [])),
            "upstream_callers": list(node.get("upstream_callers", [])),
            "business_role": node.get("business_role", "unknown"),
        }

    def downstream_chain(self, service: str, max_depth: int = 3) -> list[str]:
        graph = self.store.read("topology.json")
        chain: list[str] = []
        queue: list[tuple[str, int]] = [(service, 0)]
        visited = {service}
        while queue:
            current, depth = queue.pop(0)
            if depth >= max_depth:
                continue
            for downstream in graph.get(current, {}).get("downstream_dependencies", []):
                if downstream in visited:
                    continue
                visited.add(downstream)
                chain.append(downstream)
                queue.append((downstream, depth + 1))
        return chain

    def execute(self, service: str, max_depth: int = 5) -> ToolResult[dict[str, Any]]:
        return execute_with_retry(
            lambda: {**self.describe(service), "downstream_chain": self.downstream_chain(service, max_depth)},
            source=f"topology:{service}",
            policy=RetryPolicy(max_retries=self.max_retries),
        )
