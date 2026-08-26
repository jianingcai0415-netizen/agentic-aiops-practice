"""Declarative RCA rule definitions and JSON configuration loading."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


SUPPORTED_OPERATORS = {"eq", "ne", "gt", "gte", "lt", "lte", "contains", "in", "exists", "regex"}


@dataclass(frozen=True)
class RuleCondition:
    path: str
    operator: str
    value: Any = None

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "RuleCondition":
        path = payload.get("path")
        operator = payload.get("operator")
        if not isinstance(path, str) or not path.strip():
            raise ValueError("rule condition path must be a non-empty string")
        if operator not in SUPPORTED_OPERATORS:
            raise ValueError(f"unsupported operator: {operator!r}")
        if operator != "exists" and "value" not in payload:
            raise ValueError(f"operator {operator!r} requires a value")
        return cls(path=path.strip(), operator=operator, value=payload.get("value"))


@dataclass(frozen=True)
class RuleDefinition:
    rule_id: str
    description: str
    source: str
    conditions: tuple[RuleCondition, ...]
    score: float
    reason: str

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "RuleDefinition":
        required = {"rule_id", "description", "source", "conditions", "score", "reason"}
        missing = sorted(required - set(payload))
        if missing:
            raise ValueError(f"rule missing required fields: {', '.join(missing)}")
        for field in ("rule_id", "description", "source", "reason"):
            if not isinstance(payload[field], str) or not payload[field].strip():
                raise ValueError(f"rule {field} must be a non-empty string")
        conditions = payload["conditions"]
        if not isinstance(conditions, list) or not conditions:
            raise ValueError("rule conditions must be a non-empty list")
        score = payload["score"]
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError("rule score must be numeric")
        if not -1.0 <= float(score) <= 1.0:
            raise ValueError("rule score must be within [-1, 1]")
        return cls(
            rule_id=payload["rule_id"].strip(),
            description=payload["description"].strip(),
            source=payload["source"].strip().lower(),
            conditions=tuple(RuleCondition.from_dict(item) for item in conditions),
            score=float(score),
            reason=payload["reason"].strip(),
        )


def load_rule_definitions(path: Path) -> list[RuleDefinition]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("rule configuration must be a JSON list")
    rules = [RuleDefinition.from_dict(item) for item in raw]
    ids = [rule.rule_id for rule in rules]
    duplicates = sorted({rule_id for rule_id in ids if ids.count(rule_id) > 1})
    if duplicates:
        raise ValueError(f"duplicate rule ids: {', '.join(duplicates)}")
    return rules
