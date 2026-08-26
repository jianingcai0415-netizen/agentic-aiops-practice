from datetime import timezone

import pytest

from rca_core.schema import parse_timestamp, validate_alert, validate_evidence_item, validate_report


def test_validate_alert_returns_a_normalized_copy() -> None:
    alert = {
        "alert_id": "ALERT-TEST-001",
        "alert_name": "HighLatency",
        "service": "service_a",
        "severity": "critical",
        "starts_at": "2026-08-15T10:00:00",
        "metric": "p95_latency_seconds",
        "current_value": 4.2,
        "threshold": 1.0,
    }

    normalized = validate_alert(alert)

    assert normalized == alert
    assert normalized is not alert


def test_validate_alert_rejects_missing_required_field() -> None:
    incomplete_alert = {
        "alert_id": "ALERT-TEST-002",
        "alert_name": "HighLatency",
        "service": "service_a",
        "severity": "critical",
        "starts_at": "2026-08-15T10:00:00",
        "metric": "p95_latency_seconds",
        "current_value": 4.2,
    }

    with pytest.raises(ValueError, match="threshold"):
        validate_alert(incomplete_alert)


def test_parse_timestamp_normalizes_offsets_to_utc() -> None:
    parsed = parse_timestamp("2026-08-15T18:00:00+08:00")

    assert parsed.tzinfo == timezone.utc
    assert parsed.isoformat() == "2026-08-15T10:00:00+00:00"


def test_validate_evidence_item_requires_source_status_and_timestamp() -> None:
    item = {
        "id": "log:service_b:1",
        "source": "log",
        "service": "service_b",
        "observed_at": "2026-08-15T10:04:20Z",
        "status": "ok",
        "summary": "database timeout",
        "details": {"error_signature": "SQLLockTimeout"},
    }

    normalized = validate_evidence_item(item)

    assert normalized == item
    assert normalized is not item


def test_validate_report_rejects_unknown_evidence_reference() -> None:
    report = {
        "report_id": "RCA-TEST",
        "severity": "critical",
        "alert": {"alert_id": "A-1"},
        "root_cause_hypothesis": {"service": "service_b", "evidence_ids": ["missing"]},
        "suspected_root_causes": [],
        "evidence": {"items": [{"id": "known"}]},
        "actions": ["inspect"],
        "limitations": ["demo"],
    }

    with pytest.raises(ValueError, match="unknown evidence"):
        validate_report(report)
