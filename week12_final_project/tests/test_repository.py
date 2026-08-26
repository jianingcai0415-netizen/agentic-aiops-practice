import json

import pytest

from aiops_rca.agent import RCAService
from aiops_rca.models import Alert
from aiops_rca.repositories.report_repository import JsonReportRepository, ReportNotFoundError


def _alert() -> Alert:
    return Alert.model_validate(
        {
            "alert_id": "A-REPO-1",
            "alert_name": "HighLatency",
            "service": "service_a",
            "severity": "critical",
            "starts_at": "2026-08-15T10:10:00Z",
            "metric": "p95_latency_seconds",
            "current_value": 4.8,
            "threshold": 1.0,
        }
    )


def test_repository_atomically_saves_gets_and_lists_reports(settings):
    repository = JsonReportRepository(settings.report_dir)
    report = RCAService(settings).analyze(_alert())

    saved = repository.save(report)
    loaded = repository.get(report.report_id)
    listed = repository.list(limit=10)

    assert saved.exists()
    assert loaded.report_id == report.report_id
    assert [item.report_id for item in listed] == [report.report_id]
    assert not list(settings.report_dir.glob("*.tmp"))
    assert json.loads(saved.read_text(encoding="utf-8"))["report_id"] == report.report_id


def test_repository_raises_typed_error_for_unknown_report(settings):
    repository = JsonReportRepository(settings.report_dir)

    with pytest.raises(ReportNotFoundError, match="RCA-missing"):
        repository.get("RCA-missing")
