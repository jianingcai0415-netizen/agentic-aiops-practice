"""可解释 RCA 规则引擎：所有分数都由可审计证据贡献。"""

from __future__ import annotations

from collections import defaultdict
import re
from typing import Any

from .rule_config import RuleCondition, RuleDefinition


_MISSING = object()


def _read_path(payload: dict[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _condition_matches(item: dict[str, Any], condition: RuleCondition) -> bool:
    actual = _read_path(item, condition.path)
    if condition.operator == "exists":
        expected = True if condition.value is None else bool(condition.value)
        return (actual is not _MISSING) is expected
    if actual is _MISSING:
        return False
    expected = condition.value
    if condition.operator == "eq":
        return actual == expected
    if condition.operator == "ne":
        return actual != expected
    if condition.operator == "gt":
        return actual > expected
    if condition.operator == "gte":
        return actual >= expected
    if condition.operator == "lt":
        return actual < expected
    if condition.operator == "lte":
        return actual <= expected
    if condition.operator == "contains":
        return expected in actual
    if condition.operator == "in":
        return actual in expected
    if condition.operator == "regex":
        return bool(re.search(str(expected), str(actual), flags=re.IGNORECASE))
    raise ValueError(f"unsupported operator at runtime: {condition.operator!r}")


def evaluate_rules(
    evidence: dict[str, Any],
    rules: list[RuleDefinition] | tuple[RuleDefinition, ...],
) -> list[dict[str, Any]]:
    """Evaluate declarative rules and retain every score contribution."""

    candidates: dict[str, dict[str, Any]] = {}
    for item in evidence.get("items", []):
        for rule in rules:
            if rule.source != "*" and item.get("source") != rule.source:
                continue
            if not all(_condition_matches(item, condition) for condition in rule.conditions):
                continue
            service = str(item.get("service", "unknown"))
            candidate = candidates.setdefault(
                service,
                {
                    "service": service,
                    "raw_score": 0.0,
                    "confidence": 0.0,
                    "rule_hits": [],
                    "reasons": [],
                    "evidence_ids": [],
                    "score_trace": [],
                },
            )
            reason = rule.reason.format(service=service, item=item)
            candidate["raw_score"] += rule.score
            candidate["rule_hits"].append(rule.rule_id)
            candidate["reasons"].append(reason)
            if item.get("id"):
                candidate["evidence_ids"].append(item["id"])
            candidate["score_trace"].append(
                {
                    "rule_id": rule.rule_id,
                    "description": rule.description,
                    "contribution": rule.score,
                    "evidence_id": item.get("id"),
                    "reason": reason,
                }
            )
    ranked = sorted(candidates.values(), key=lambda row: (-row["raw_score"], row["service"]))
    for candidate in ranked:
        candidate["raw_score"] = round(candidate["raw_score"], 4)
        candidate["confidence"] = round(max(0.0, min(0.99, candidate["raw_score"])), 2)
        candidate["rule_hits"] = list(dict.fromkeys(candidate["rule_hits"]))
        candidate["evidence_ids"] = list(dict.fromkeys(candidate["evidence_ids"]))
    return ranked


def _candidate_store() -> dict[str, dict[str, Any]]:
    return defaultdict(
        lambda: {
            "service": "",
            "raw_confidence": 0.0,
            "confidence": 0.0,
            "hypothesis": "",
            "rule_hits": [],
            "reasons": [],
            "evidence_ids": [],
        }
    )


def _add(
    candidates: dict[str, dict[str, Any]],
    service: str,
    rule_id: str,
    reason: str,
    score: float,
    evidence_ids: list[str],
) -> None:
    candidate = candidates[service]
    candidate["service"] = service
    candidate["raw_confidence"] += score
    candidate["rule_hits"].append(rule_id)
    candidate["reasons"].append(reason)
    candidate["evidence_ids"].extend(evidence_ids)


def _hypothesis(service: str, candidate: dict[str, Any]) -> str:
    rules = set(candidate["rule_hits"])
    if "recent_deployment_with_symptom" in rules:
        return f"{service} 的近期发布与错误/延迟异常时间相邻，疑似发布回归。"
    if "database_lock_signature" in rules:
        return f"{service} 出现数据库锁等待或连接超时迹象，可能阻塞上游请求。"
    if "dependent_service_degradation" in rules:
        return f"{service} 的性能或可用性异常，可能通过调用链拖慢上游服务。"
    return f"{service} 出现可观测性异常，需要结合更多实时证据确认。"


def apply_rules(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    """根据统一证据包输出按置信度排序的根因候选。"""
    candidates = _candidate_store()
    alert_service = evidence["alert"]["service"]
    downstream = set(evidence["topology"]["downstream_chain"])
    metric_items = [item for item in evidence["items"] if item["source"] == "metric"]
    log_items = [item for item in evidence["items"] if item["source"] == "log"]

    for item in metric_items:
        signals = set(item["details"]["signals"])
        if signals == {"no_threshold_breach"}:
            continue
        score = 0.15 if item["service"] == alert_service else 0.20
        _add(
            candidates,
            item["service"],
            "metric_breach",
            item["summary"],
            score,
            [item["id"]],
        )

    for item in log_items:
        _add(
            candidates,
            item["service"],
            "error_log_signature",
            item["summary"],
            0.25,
            [item["id"]],
        )
        signature = item["details"]["error_signature"].lower()
        if any(token in signature for token in ("sql", "lock", "database")):
            database_targets = [service for service in downstream if "mysql" in service or "db" in service]
            for database in database_targets:
                _add(
                    candidates,
                    database,
                    "database_lock_signature",
                    f"{item['service']} 的日志指向数据库锁等待/超时",
                    0.45,
                    [item["id"]],
                )

    for item in (item for item in evidence["items"] if item["source"] == "deployment"):
        if item["details"].get("causality_hint") == "high":
            score = 1.0 if item["service"] == alert_service else 0.20
            _add(
                candidates,
                item["service"],
                "recent_deployment_with_symptom",
                item["summary"],
                score,
                [item["id"]],
            )

    for item in (item for item in evidence["items"] if item["source"] == "topology"):
        _add(
            candidates,
            item["service"],
            "dependent_service_degradation",
            item["summary"],
            item["details"]["weight"],
            [item["id"]],
        )

    # 用未截断的累计分数排序，再将展示给人的置信度限制到 [0, 0.99]。
    # 否则多个候选都显示为 0.99 时，真正证据更强的一方会丢失排序优势。
    ranked = sorted(candidates.values(), key=lambda item: (-item["raw_confidence"], item["service"]))
    for candidate in ranked:
        candidate["evidence_ids"] = list(dict.fromkeys(candidate["evidence_ids"]))
        candidate["rule_hits"] = list(dict.fromkeys(candidate["rule_hits"]))
        candidate["confidence"] = round(min(candidate["raw_confidence"], 0.99), 2)
        candidate["hypothesis"] = _hypothesis(candidate["service"], candidate)
        del candidate["raw_confidence"]
    return ranked
