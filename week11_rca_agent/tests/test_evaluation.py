from rca_core.evaluation import evaluate_reports


def _report(alert_id: str, root: str, evidence_ids: list[str], source_status: dict) -> dict:
    return {
        "alert": {"alert_id": alert_id},
        "root_cause_hypothesis": {
            "service": root,
            "confidence": 0.8,
            "evidence_ids": evidence_ids,
        },
        "evidence": {"source_status": source_status},
    }


def test_evaluation_reports_accuracy_coverage_and_source_availability() -> None:
    reports = [
        _report("A-1", "mysql", ["log:1"], {"logs": {"status": "ok"}, "metrics": {"status": "ok"}}),
        _report("A-2", "redis", [], {"logs": {"status": "unavailable"}, "metrics": {"status": "ok"}}),
    ]

    result = evaluate_reports(reports, {"A-1": "mysql", "A-2": "payment_gateway"})

    assert result["scenario_count"] == 2
    assert result["root_cause_accuracy"] == 0.5
    assert result["evidence_citation_coverage"] == 0.5
    assert result["source_availability_rate"] == 0.75
    assert result["mismatches"][0]["alert_id"] == "A-2"


def test_evaluation_rejects_missing_expectation() -> None:
    reports = [_report("A-1", "mysql", ["log:1"], {})]

    try:
        evaluate_reports(reports, {})
    except ValueError as exc:
        assert "missing expected root" in str(exc)
    else:
        raise AssertionError("evaluation must reject a scenario without ground truth")
