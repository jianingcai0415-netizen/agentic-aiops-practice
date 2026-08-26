"""Deterministic collection of topology, metric, log, deployment, and history evidence."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ..config import Settings
from ..models import Alert
from ..tools import DeploymentTool, HistoryTool, LogTool, MetricsTool, TopologyTool


def as_naive(value: datetime) -> datetime:
    return value.replace(tzinfo=None)


class EvidenceOrchestrator:
    """Owns evidence order; the RCA service never reads local files directly."""

    def __init__(
        self,
        settings: Settings,
        metrics: MetricsTool,
        logs: LogTool,
        deployments: DeploymentTool,
        topology: TopologyTool,
        history: HistoryTool,
    ) -> None:
        self.settings = settings
        self.metrics = metrics
        self.logs = logs
        self.deployments = deployments
        self.topology = topology
        self.history = history

    def derive_windows(self, alert: Alert) -> dict[str, dict[str, str]]:
        alert_time = as_naive(alert.starts_at)
        return {
            "metrics": {
                "start": (alert_time - timedelta(minutes=self.settings.metrics_window_minutes)).isoformat(),
                "end": (alert_time + timedelta(minutes=5)).isoformat(),
            },
            "logs": {
                "start": (alert_time - timedelta(minutes=self.settings.logs_window_minutes)).isoformat(),
                "end": (alert_time + timedelta(minutes=5)).isoformat(),
            },
            "deployments": {
                "start": (alert_time - timedelta(hours=self.settings.deployment_lookback_hours)).isoformat(),
                "end": (alert_time + timedelta(minutes=5)).isoformat(),
            },
        }

    def collect(self, alert: Alert) -> dict[str, Any]:
        alert_time = as_naive(alert.starts_at)
        windows = self.derive_windows(alert)
        source_status: dict[str, dict[str, Any]] = {}
        topology_result = self.topology.execute(alert.service)
        source_status[topology_result.source] = topology_result.audit()
        root_topology = topology_result.data or {
            "service": alert.service,
            "downstream_dependencies": [],
            "upstream_callers": [],
            "business_role": "unknown",
            "downstream_chain": [],
        }
        downstream = root_topology.get("downstream_chain", [])
        services = [alert.service, *downstream]
        log_start = datetime.fromisoformat(windows["logs"]["start"])
        log_end = datetime.fromisoformat(windows["logs"]["end"])
        deploy_start = datetime.fromisoformat(windows["deployments"]["start"])
        deploy_end = datetime.fromisoformat(windows["deployments"]["end"])

        metrics: dict[str, Any] = {}
        logs: dict[str, Any] = {}
        deployments: dict[str, Any] = {}
        for service in services:
            metric_result = self.metrics.execute(service)
            source_status[metric_result.source] = metric_result.audit()
            metrics[service] = metric_result.data or {
                "status": "unavailable", "service": service, "summary": {}, "signals": []
            }
            log_result = self.logs.execute(service, log_start, log_end)
            source_status[log_result.source] = log_result.audit()
            logs[service] = log_result.data or {
                "status": "unavailable", "service": service, "matched_count": 0, "top_errors": []
            }
            deployment_result = self.deployments.execute(service, deploy_start, deploy_end, alert_time)
            source_status[deployment_result.source] = deployment_result.audit()
            deployments[service] = deployment_result.data or {
                "status": "unavailable", "service": service, "deployments": []
            }
        history_result = self.history.execute(services)
        source_status[history_result.source] = history_result.audit()

        return {
            "topology": root_topology,
            "metrics": metrics,
            "logs": logs,
            "deployments": deployments,
            "similar_cases": history_result.data or [],
            "windows": windows,
            "source_status": source_status,
        }
