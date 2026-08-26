"""Strict input, evidence, and RCA report contracts used by Week11."""

from __future__ import annotations

import math
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Mapping


REQUIRED_ALERT_FIELDS = {
    "alert_id", "alert_name", "service", "severity", "starts_at",
    "metric", "current_value", "threshold",
}
VALID_SEVERITIES = {"info", "warning", "critical"}
VALID_EVIDENCE_SOURCES = {"metric", "log", "trace", "deployment", "topology", "history"}
VALID_EVIDENCE_STATUSES = {"ok", "partial", "empty", "unavailable", "error"}


def _non_empty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _finite_number(value: Any, field: str) -> float | int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be numeric")
    if not math.isfinite(float(value)):
        raise ValueError(f"{field} must be finite")
    return value


def parse_timestamp(value: str) -> datetime:
    """Parse ISO 8601 input and normalize it to an aware UTC datetime."""

    _non_empty_string(value, "timestamp")
    normalized = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"invalid ISO 8601 time: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_time(value: str) -> datetime:
    """Backward-compatible alias retained for earlier daily exercises."""

    return parse_timestamp(value)


def validate_alert(alert: Mapping[str, Any]) -> dict[str, Any]:
    """Validate an alert and return a detached, normalized dictionary."""

    if not isinstance(alert, Mapping):
        raise ValueError("alert must be a mapping")
    missing = sorted(REQUIRED_ALERT_FIELDS - set(alert))
    if missing:
        raise ValueError(f"alert missing required fields: {', '.join(missing)}")
    normalized = deepcopy(dict(alert))
    for field in ("alert_id", "alert_name", "service", "metric"):
        normalized[field] = _non_empty_string(normalized[field], field)
    severity = _non_empty_string(normalized["severity"], "severity").lower()
    if severity not in VALID_SEVERITIES:
        raise ValueError(f"unsupported severity: {severity!r}")
    normalized["severity"] = severity
    parse_timestamp(normalized["starts_at"])
    normalized["current_value"] = _finite_number(normalized["current_value"], "current_value")
    normalized["threshold"] = _finite_number(normalized["threshold"], "threshold")
    if "labels" in normalized and not isinstance(normalized["labels"], Mapping):
        raise ValueError("labels must be a mapping")
    if "description" in normalized and not isinstance(normalized["description"], str):
        raise ValueError("description must be a string")
    return normalized


def validate_evidence_item(item: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one normalized evidence item before rule evaluation."""

    if not isinstance(item, Mapping):
        raise ValueError("evidence item must be a mapping")
    required = {"id", "source", "service", "observed_at", "status", "summary", "details"}
    missing = sorted(required - set(item))
    if missing:
        raise ValueError(f"evidence item missing required fields: {', '.join(missing)}")
    normalized = deepcopy(dict(item))
    for field in ("id", "service", "summary"):
        normalized[field] = _non_empty_string(normalized[field], field)
    source = _non_empty_string(normalized["source"], "source").lower()
    if source not in VALID_EVIDENCE_SOURCES:
        raise ValueError(f"unsupported evidence source: {source!r}")
    normalized["source"] = source
    status = _non_empty_string(normalized["status"], "status").lower()
    if status not in VALID_EVIDENCE_STATUSES:
        raise ValueError(f"unsupported evidence status: {status!r}")
    normalized["status"] = status
    parse_timestamp(normalized["observed_at"])
    if not isinstance(normalized["details"], Mapping):
        raise ValueError("evidence details must be a mapping")
    normalized["details"] = deepcopy(dict(normalized["details"]))
    return normalized


def _report_evidence_ids(report: Mapping[str, Any]) -> set[str]:
    evidence = report.get("evidence", {})
    if not isinstance(evidence, Mapping):
        raise ValueError("report evidence must be a mapping")
    items = evidence.get("items", [])
    if not isinstance(items, list):
        raise ValueError("report evidence.items must be a list")
    ids: set[str] = set()
    for item in items:
        if not isinstance(item, Mapping) or not isinstance(item.get("id"), str):
            raise ValueError("each report evidence item must contain an id")
        if item["id"] in ids:
            raise ValueError(f"duplicate evidence id: {item['id']}")
        ids.add(item["id"])
    return ids


def validate_report(report: Mapping[str, Any]) -> dict[str, Any]:
    """Validate report structure and every evidence reference."""

    if not isinstance(report, Mapping):
        raise ValueError("report must be a mapping")
    required = {
        "report_id", "severity", "alert", "root_cause_hypothesis",
        "suspected_root_causes", "evidence", "actions", "limitations",
    }
    missing = sorted(required - set(report))
    if missing:
        raise ValueError(f"report missing required fields: {', '.join(missing)}")
    normalized = deepcopy(dict(report))
    known_ids = _report_evidence_ids(normalized)
    references: list[str] = []
    root = normalized["root_cause_hypothesis"]
    if not isinstance(root, Mapping):
        raise ValueError("root_cause_hypothesis must be a mapping")
    references.extend(root.get("evidence_ids", []))
    candidates = normalized["suspected_root_causes"]
    if not isinstance(candidates, list):
        raise ValueError("suspected_root_causes must be a list")
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            raise ValueError("each suspected root cause must be a mapping")
        references.extend(candidate.get("evidence_ids", []))
    unknown = sorted(set(references) - known_ids)
    if unknown:
        raise ValueError(f"report references unknown evidence: {', '.join(unknown)}")
    if not isinstance(normalized["actions"], list) or not normalized["actions"]:
        raise ValueError("report actions must be a non-empty list")
    if not isinstance(normalized["limitations"], list) or not normalized["limitations"]:
        raise ValueError("report limitations must be a non-empty list")
    return normalized
