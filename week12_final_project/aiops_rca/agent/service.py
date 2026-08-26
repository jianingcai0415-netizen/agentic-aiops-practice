"""Application service that turns a validated alert into an advisory RCA report."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from ..config import Settings
from ..models import Alert, RCAReport, RootCauseHypothesis
from ..observability import ObservabilityMetrics, bind_log_context, configure_json_logging
from ..repositories import JsonReportRepository
from ..tools import DeploymentTool, HistoryTool, JsonEvidenceStore, LogTool, MetricsTool, TopologyTool
from .evidence import EvidenceOrchestrator
from .rules import RuleEvaluator


class RCAService:
    """Stable orchestration boundary for CLI, API, and future Alertmanager adapters."""

    def __init__(
        self,
        settings: Settings,
        *,
        repository: JsonReportRepository | None = None,
        metrics: ObservabilityMetrics | None = None,
    ) -> None:
        self.settings = settings
        self.repository = repository or JsonReportRepository(settings.report_dir)
        self.metrics = metrics or ObservabilityMetrics()
        self.logger = configure_json_logging("aiops_rca_service", level=settings.log_level)
        store = JsonEvidenceStore(settings.data_dir)
        self.orchestrator = EvidenceOrchestrator(
            settings=settings,
            metrics=MetricsTool(store, settings),
            logs=LogTool(store, settings),
            deployments=DeploymentTool(store, settings.tool_max_retries),
            topology=TopologyTool(store, settings.tool_max_retries),
            history=HistoryTool(store, settings.tool_max_retries),
        )
        self.rules = RuleEvaluator()

    def analyze(self, alert: Alert, analysis_id: str | None = None) -> RCAReport:
        active_analysis_id = analysis_id or f"anl-{uuid4().hex}"
        started = perf_counter()
        with bind_log_context(analysis_id=active_analysis_id):
            self.logger.info("analysis_started", extra={"alert_id": alert.alert_id, "severity": alert.severity})
            try:
                report = self._analyze(alert, active_analysis_id)
                self.repository.save(report)
            except Exception:
                self.metrics.observe_analysis("error", alert.severity, perf_counter() - started)
                self.logger.exception("analysis_failed", extra={"alert_id": alert.alert_id})
                raise
            self.metrics.observe_analysis("success", alert.severity, perf_counter() - started)
            for source, status in report.evidence.get("source_status", {}).items():
                if status.get("status") in {"error", "timeout"}:
                    self.metrics.observe_tool_failure(source, status["status"])
            self.logger.info(
                "analysis_completed",
                extra={
                    "alert_id": alert.alert_id,
                    "report_id": report.report_id,
                    "root_cause": report.root_cause_hypothesis.service,
                },
            )
            return report

    def _analyze(self, alert: Alert, analysis_id: str) -> RCAReport:
        evidence = self.orchestrator.collect(alert)
        candidates = self.rules.evaluate(alert.service, evidence)
        top = candidates[0] if candidates else None
        if top is None:
            hypothesis = RootCauseHypothesis(
                service=alert.service,
                confidence=0.2,
                summary=f"Evidence is insufficient to isolate a root cause for {alert.service}.",
            )
        else:
            hypothesis = RootCauseHypothesis(
                service=top.service,
                confidence=top.confidence,
                summary=f"{top.service} is most suspicious because {'; '.join(top.reasons)}.",
            )

        actions = [
            f"Check logs and traces for {hypothesis.service} around {alert.starts_at.isoformat()}.",
            f"Compare {alert.service} with downstream metrics before treating the alerting service as the root cause.",
            "Have the service owner review a rollback or mitigation plan; no automated remediation is executed.",
        ]
        degraded_sources = [
            name for name, status in evidence.get("source_status", {}).items()
            if status.get("status") in {"error", "timeout"}
        ]
        limitations = [
            "Local JSON demo evidence is used instead of live Prometheus, log, trace, and CI/CD systems.",
            "Rule weights are transparent heuristics and do not prove causality.",
            "No automatic remediation is executed; this project keeps humans in the loop.",
        ]
        if degraded_sources:
            limitations.append(f"Analysis ran in degraded mode because these sources failed: {', '.join(degraded_sources)}.")
        return RCAReport(
            analysis_id=analysis_id,
            report_id=f"RCA-{analysis_id}",
            alert=alert,
            generated_at=datetime.now(timezone.utc),
            severity=alert.severity,
            root_cause_hypothesis=hypothesis,
            suspected_root_causes=candidates,
            evidence=evidence,
            actions=actions,
            limitations=limitations,
        )

    def save_report(self, report: RCAReport, output_path: Path | None = None) -> Path:
        if output_path is None:
            return self.repository.save(report)
        target = output_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")
        return target
