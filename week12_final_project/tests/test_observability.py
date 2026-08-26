import io
import json

from prometheus_client import CollectorRegistry, generate_latest

from aiops_rca.agent import RCAService
from aiops_rca.models import Alert
from aiops_rca.observability.json_logging import bind_log_context, configure_json_logging
from aiops_rca.observability.metrics import ObservabilityMetrics


def _alert() -> Alert:
    return Alert.model_validate(
        {
            "alert_id": "A-OBS-1",
            "alert_name": "HighLatency",
            "service": "service_a",
            "severity": "critical",
            "starts_at": "2026-08-15T10:10:00Z",
            "metric": "p95_latency_seconds",
            "current_value": 4.8,
            "threshold": 1.0,
        }
    )


def test_json_logger_injects_request_and_analysis_context():
    stream = io.StringIO()
    logger = configure_json_logging("rca-test", stream=stream)

    with bind_log_context(request_id="req-123", analysis_id="anl-456"):
        logger.info("analysis_started", extra={"alert_id": "A-OBS-1"})

    payload = json.loads(stream.getvalue())
    assert payload["service"] == "rca-test"
    assert payload["request_id"] == "req-123"
    assert payload["analysis_id"] == "anl-456"
    assert payload["event"] == "analysis_started"
    assert payload["alert_id"] == "A-OBS-1"


def test_service_records_analysis_metrics_and_persists_report(settings):
    registry = CollectorRegistry()
    metrics = ObservabilityMetrics(registry=registry)
    service = RCAService(settings, metrics=metrics)

    report = service.analyze(_alert(), analysis_id="anl-observability")
    exposition = generate_latest(registry).decode("utf-8")

    assert report.analysis_id == "anl-observability"
    assert (settings.report_dir / f"{report.report_id}.json").exists()
    assert 'aiops_rca_analyses_total{outcome="success",severity="critical"} 1.0' in exposition
    assert "aiops_rca_analysis_duration_seconds_count 1.0" in exposition
