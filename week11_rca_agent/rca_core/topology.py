"""Service graph traversal, propagation scoring, and blast-radius analysis."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass(frozen=True)
class ServiceGraph:
    """A directed service dependency graph with derived reverse edges."""

    downstream: dict[str, tuple[str, ...]]
    upstream: dict[str, tuple[str, ...]]

    @classmethod
    def from_records(cls, records: Mapping[str, Mapping[str, Any]]) -> "ServiceGraph":
        downstream: dict[str, tuple[str, ...]] = {}
        reverse: dict[str, set[str]] = defaultdict(set)
        all_nodes = set(records)
        for service, record in records.items():
            dependencies = record.get("downstream_dependencies", [])
            if not isinstance(dependencies, list) or not all(isinstance(item, str) for item in dependencies):
                raise ValueError(f"downstream_dependencies for {service!r} must be a string list")
            unique = tuple(dict.fromkeys(item.strip() for item in dependencies if item.strip()))
            downstream[service] = unique
            all_nodes.update(unique)
            for dependency in unique:
                reverse[dependency].add(service)

        for node in all_nodes:
            downstream.setdefault(node, ())
            declared = records.get(node, {}).get("upstream_callers", [])
            if isinstance(declared, list):
                reverse[node].update(item for item in declared if isinstance(item, str) and item.strip())
        upstream = {node: tuple(sorted(reverse.get(node, set()))) for node in all_nodes}
        return cls(downstream=downstream, upstream=upstream)

    def direct_downstream(self, service: str) -> list[str]:
        return list(self.downstream.get(service, ()))

    def direct_upstream(self, service: str) -> list[str]:
        return list(self.upstream.get(service, ()))

    def depths_from(self, service: str, max_depth: int = 5) -> dict[str, int]:
        if max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        depths: dict[str, int] = {service: 0}
        queue: deque[str] = deque([service])
        while queue:
            current = queue.popleft()
            depth = depths[current]
            if depth >= max_depth:
                continue
            for dependency in self.downstream.get(current, ()):
                next_depth = depth + 1
                if dependency not in depths or next_depth < depths[dependency]:
                    depths[dependency] = next_depth
                    queue.append(dependency)
        return depths

    def downstream_paths(self, service: str, max_depth: int = 5) -> list[list[str]]:
        """Return every simple path prefix, preventing cycles per path."""

        if max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        paths: list[list[str]] = []
        queue: deque[list[str]] = deque([[service]])
        while queue:
            path = queue.popleft()
            if len(path) - 1 >= max_depth:
                continue
            for dependency in self.downstream.get(path[-1], ()):
                if dependency in path:
                    continue
                next_path = [*path, dependency]
                paths.append(next_path)
                queue.append(next_path)
        return paths

    def blast_radius(self, service: str, max_depth: int = 5) -> dict[str, Any]:
        """Traverse reverse edges to estimate which callers can be affected."""

        if max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        affected: list[str] = []
        paths: list[list[str]] = []
        queue: deque[list[str]] = deque([[service]])
        visited = {service}
        while queue:
            path = queue.popleft()
            if len(path) - 1 >= max_depth:
                continue
            for caller in self.upstream.get(path[-1], ()):
                if caller in path or caller in visited:
                    continue
                visited.add(caller)
                affected.append(caller)
                next_path = [*path, caller]
                paths.append(next_path)
                queue.append(next_path)
        return {
            "root_service": service,
            "affected_services": affected,
            "affected_count": len(affected),
            "max_upstream_depth": max((len(path) - 1 for path in paths), default=0),
            "paths": paths,
        }


def get_downstream_chain(service: str, topology: dict[str, Any], max_depth: int = 3) -> list[str]:
    graph = ServiceGraph.from_records(topology)
    depths = graph.depths_from(service, max_depth=max_depth)
    return [node for node, _ in sorted(depths.items(), key=lambda row: (row[1], row[0])) if node != service]


def metric_signals(summary: Mapping[str, Any]) -> list[str]:
    signals: list[str] = []
    if summary.get("error_rate", 0.0) >= 0.1:
        signals.append("error_rate_breached")
    if summary.get("p95_latency_seconds", 0.0) >= 1.0:
        signals.append("latency_breached")
    if summary.get("cpu_usage_percent", 0.0) >= 85.0:
        signals.append("cpu_saturation")
    if summary.get("memory_usage_percent", 0.0) >= 85.0:
        signals.append("memory_saturation")
    if summary.get("qps_drop_percent", 0.0) >= 40.0:
        signals.append("traffic_drop")
    return signals or ["no_threshold_breach"]


def _candidate_weight(signals: Iterable[str], depth: int) -> float:
    severity = {
        "error_rate_breached": 0.25,
        "latency_breached": 0.20,
        "cpu_saturation": 0.15,
        "memory_saturation": 0.15,
        "traffic_drop": 0.15,
    }
    signal_score = sum(severity.get(signal, 0.0) for signal in signals)
    depth_bonus = min(depth, 4) * 0.12
    return round(signal_score + depth_bonus, 3)


def analyze_propagation(
    alert_service: str,
    topology: dict[str, Any],
    metrics: dict[str, dict[str, Any]],
    max_depth: int = 5,
) -> dict[str, Any]:
    """Rank unhealthy downstream nodes using real graph depth and signal strength."""

    graph = ServiceGraph.from_records(topology)
    depths = graph.depths_from(alert_service, max_depth=max_depth)
    chain = [node for node, depth in sorted(depths.items(), key=lambda row: (row[1], row[0])) if node != alert_service]
    candidates: list[dict[str, Any]] = []
    for service in chain:
        signals = metric_signals(metrics.get(service, {}))
        if signals == ["no_threshold_breach"]:
            continue
        depth = depths[service]
        candidates.append(
            {
                "service": service,
                "weight": _candidate_weight(signals, depth),
                "depth": depth,
                "signals": signals,
                "paths": [path for path in graph.downstream_paths(alert_service, max_depth) if path[-1] == service],
                "blast_radius": graph.blast_radius(service, max_depth=max_depth),
            }
        )
    candidates.sort(key=lambda item: (-item["weight"], -item["depth"], item["service"]))
    return {
        "alert_service": alert_service,
        "downstream_chain": chain,
        "direct_upstream": graph.direct_upstream(alert_service),
        "propagation_candidates": candidates,
    }
