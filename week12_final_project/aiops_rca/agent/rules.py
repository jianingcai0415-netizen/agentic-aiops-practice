"""Explainable rule evaluation. Scores are evidence weights, not causal certainty."""

from __future__ import annotations

from typing import Any

from ..models import CandidateCause


def _add_candidate(
    candidates: dict[str, dict[str, Any]],
    service: str,
    reason: str,
    weight: float,
    evidence: dict[str, Any],
) -> None:
    current = candidates.setdefault(service, {"service": service, "confidence": 0.0, "reasons": [], "evidence": []})
    current["confidence"] += weight
    current["reasons"].append(reason)
    current["evidence"].append(evidence)


class RuleEvaluator:
    def evaluate(self, alert_service: str, evidence: dict[str, Any]) -> list[CandidateCause]:
        candidates: dict[str, dict[str, Any]] = {}
        for service, metric_result in evidence["metrics"].items():
            signals = metric_result.get("signals", [])
            if "error_rate_breached" in signals or "latency_breached" in signals:
                _add_candidate(candidates, service, "metrics threshold breached", 0.25, metric_result)

        for service, log_result in evidence["logs"].items():
            top_errors = log_result.get("top_errors", [])
            if top_errors:
                _add_candidate(candidates, service, "high-signal error logs found", 0.30, top_errors[0])

        for service, deployment_result in evidence["deployments"].items():
            for deployment in deployment_result.get("deployments", []):
                if deployment.get("causality_hint") == "high":
                    _add_candidate(candidates, service, "recent deployment is temporally correlated", 0.35, deployment)

        for service in evidence["topology"]["downstream_chain"]:
            if service in candidates:
                _add_candidate(candidates, service, f"{service} is downstream of {alert_service}", 0.15, {"downstream_of": alert_service})

        ranked = sorted(candidates.values(), key=lambda item: item["confidence"], reverse=True)
        return [CandidateCause(**{**candidate, "confidence": round(min(candidate["confidence"], 0.99), 2)}) for candidate in ranked]
