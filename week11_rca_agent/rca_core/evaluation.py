"""Offline evaluation metrics for evidence-grounded RCA reports."""

from __future__ import annotations

from statistics import mean
from typing import Any, Mapping, Sequence


def evaluate_reports(
    reports: Sequence[Mapping[str, Any]],
    expected_roots: Mapping[str, str],
) -> dict[str, Any]:
    """Compare reports with sandbox ground truth without using misleading accuracy alone."""
    if not reports:
        raise ValueError("reports cannot be empty")

    scenario_rows: list[dict[str, Any]] = []
    source_checks = 0
    available_sources = 0
    for report in reports:
        alert_id = report.get("alert", {}).get("alert_id")
        if not isinstance(alert_id, str) or alert_id not in expected_roots:
            raise ValueError(f"missing expected root for alert: {alert_id!r}")
        hypothesis = report.get("root_cause_hypothesis", {})
        predicted = hypothesis.get("service")
        expected = expected_roots[alert_id]
        evidence_ids = hypothesis.get("evidence_ids", [])
        source_status = report.get("evidence", {}).get("source_status", {})
        if isinstance(source_status, Mapping):
            for status in source_status.values():
                source_checks += 1
                if isinstance(status, Mapping) and status.get("status") in {"ok", "partial", "empty"}:
                    available_sources += 1
        scenario_rows.append(
            {
                "alert_id": alert_id,
                "expected_root": expected,
                "predicted_root": predicted,
                "correct": predicted == expected,
                "confidence": float(hypothesis.get("confidence", 0.0)),
                "evidence_cited": bool(evidence_ids),
                "evidence_count": len(evidence_ids) if isinstance(evidence_ids, list) else 0,
            }
        )

    scenario_count = len(scenario_rows)
    mismatches = [row for row in scenario_rows if not row["correct"]]
    return {
        "scenario_count": scenario_count,
        "correct_root_causes": scenario_count - len(mismatches),
        "root_cause_accuracy": round((scenario_count - len(mismatches)) / scenario_count, 4),
        "evidence_citation_coverage": round(
            sum(row["evidence_cited"] for row in scenario_rows) / scenario_count, 4
        ),
        "source_availability_rate": round(available_sources / source_checks, 4) if source_checks else 1.0,
        "mean_confidence": round(mean(row["confidence"] for row in scenario_rows), 4),
        "mismatches": mismatches,
        "scenarios": scenario_rows,
    }
