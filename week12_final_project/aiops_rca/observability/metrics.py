"""Prometheus metrics for both HTTP traffic and the RCA workflow itself."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest


class ObservabilityMetrics:
    def __init__(self, registry: CollectorRegistry | None = None) -> None:
        self.registry = registry or CollectorRegistry()
        self.http_requests = Counter(
            "aiops_rca_http_requests_total",
            "HTTP requests handled by the RCA API.",
            ("method", "route", "status"),
            registry=self.registry,
        )
        self.http_duration = Histogram(
            "aiops_rca_http_request_duration_seconds",
            "RCA API request duration.",
            ("method", "route"),
            registry=self.registry,
        )
        self.analyses = Counter(
            "aiops_rca_analyses_total",
            "Completed RCA analyses.",
            ("outcome", "severity"),
            registry=self.registry,
        )
        self.analysis_duration = Histogram(
            "aiops_rca_analysis_duration_seconds",
            "End-to-end RCA analysis duration.",
            registry=self.registry,
        )
        self.tool_failures = Counter(
            "aiops_rca_tool_failures_total",
            "Evidence tool failures contained by the workflow.",
            ("source", "status"),
            registry=self.registry,
        )

    def observe_http(self, method: str, route: str, status: int, duration_seconds: float) -> None:
        self.http_requests.labels(method=method, route=route, status=str(status)).inc()
        self.http_duration.labels(method=method, route=route).observe(duration_seconds)

    def observe_analysis(self, outcome: str, severity: str, duration_seconds: float) -> None:
        self.analyses.labels(outcome=outcome, severity=severity).inc()
        self.analysis_duration.observe(duration_seconds)

    def observe_tool_failure(self, source: str, status: str) -> None:
        self.tool_failures.labels(source=source, status=status).inc()

    def render(self) -> bytes:
        return generate_latest(self.registry)
