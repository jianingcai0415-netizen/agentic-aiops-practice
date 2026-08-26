import json

import pytest

from rca_core.evidence import collect_evidence
from rca_core.rule_config import RuleDefinition
from rca_core.rules import apply_rules, evaluate_rules


def test_recent_deployment_and_error_signal_prioritize_released_service(data_dir) -> None:
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    deployment_alert = next(alert for alert in alerts if alert["alert_id"] == "ALERT-071-001")

    candidates = apply_rules(collect_evidence(deployment_alert, data_dir))

    assert candidates[0]["service"] == "service_b"
    assert "recent_deployment_with_symptom" in candidates[0]["rule_hits"]
    assert candidates[0]["confidence"] >= 0.7


def test_declarative_rule_supports_nested_numeric_comparison() -> None:
    evidence = {
        "items": [
            {
                "id": "metric:service_a",
                "source": "metric",
                "service": "service_a",
                "details": {"summary": {"error_rate": 0.32}},
            }
        ]
    }
    rule = RuleDefinition.from_dict(
        {
            "rule_id": "high_error_rate",
            "description": "Error rate exceeds production threshold",
            "source": "metric",
            "conditions": [
                {"path": "details.summary.error_rate", "operator": "gte", "value": 0.1}
            ],
            "score": 0.35,
            "reason": "{service} error rate is above threshold",
        }
    )

    candidates = evaluate_rules(evidence, [rule])

    assert candidates[0]["service"] == "service_a"
    assert candidates[0]["raw_score"] == 0.35
    assert candidates[0]["score_trace"][0]["rule_id"] == "high_error_rate"


def test_rule_definition_rejects_unsupported_operator() -> None:
    with pytest.raises(ValueError, match="unsupported operator"):
        RuleDefinition.from_dict(
            {
                "rule_id": "bad",
                "description": "bad",
                "source": "metric",
                "conditions": [{"path": "details.value", "operator": "approximately", "value": 1}],
                "score": 0.1,
                "reason": "bad",
            }
        )


def test_negative_rule_reduces_candidate_score_without_hiding_trace() -> None:
    evidence = {
        "items": [
            {
                "id": "metric:service_a",
                "source": "metric",
                "service": "service_a",
                "details": {"summary": {"error_rate": 0.0}},
            }
        ]
    }
    rules = [
        RuleDefinition.from_dict(
            {
                "rule_id": "healthy_error_rate",
                "description": "Healthy error rate is counter evidence",
                "source": "metric",
                "conditions": [{"path": "details.summary.error_rate", "operator": "lte", "value": 0.01}],
                "score": -0.2,
                "reason": "{service} error rate remains healthy",
            }
        )
    ]

    candidate = evaluate_rules(evidence, rules)[0]

    assert candidate["raw_score"] == -0.2
    assert candidate["score_trace"][0]["contribution"] == -0.2
