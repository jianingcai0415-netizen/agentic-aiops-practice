import json
from pathlib import Path

from aiops_rca.agent import RCAService
from aiops_rca.models import Alert
from aiops_rca.tools.base import ToolResult


PROJECT_DIR = Path(__file__).resolve().parents[1]


def load_alert(alert_id: str) -> Alert:
    alerts = json.loads((PROJECT_DIR / "data" / "alerts.json").read_text(encoding="utf-8"))
    return Alert.model_validate(next(item for item in alerts if item["alert_id"] == alert_id))


def test_service_collects_all_evidence_sources_and_ranks_root_cause(settings):
    report = RCAService(settings).analyze(load_alert("ALERT-071-002"))

    assert set(report.evidence) == {"topology", "metrics", "logs", "deployments", "similar_cases", "windows", "source_status"}
    assert report.root_cause_hypothesis.service == "service_b"
    assert report.root_cause_hypothesis.confidence >= 0.9


def test_service_report_is_advisory_and_traceable(settings):
    report = RCAService(settings).analyze(load_alert("ALERT-071-001"))

    assert report.actions
    assert any("No automatic remediation" in limit for limit in report.limitations)
    assert report.suspected_root_causes[0].evidence
    assert report.alert.alert_id == "ALERT-071-001"
    assert report.analysis_id


def test_service_writes_json_report_to_configured_output(settings):
    service = RCAService(settings)
    report = service.analyze(load_alert("ALERT-071-003"))

    output = service.save_report(report)

    assert output.exists()
    assert json.loads(output.read_text(encoding="utf-8"))["report_id"] == report.report_id


def test_service_degrades_when_one_tool_fails(settings):
    service = RCAService(settings)
    service.orchestrator.logs.execute = lambda *args, **kwargs: ToolResult(
        source="logs:service_a",
        status="error",
        data=None,
        duration_ms=1.2,
        attempts=2,
        error_type="OSError",
        error="log backend unavailable",
    )

    report = service.analyze(load_alert("ALERT-071-002"))

    assert report.root_cause_hypothesis.service
    assert report.evidence["source_status"]["logs:service_a"]["status"] == "error"
    assert any("degraded" in limit.lower() for limit in report.limitations)
