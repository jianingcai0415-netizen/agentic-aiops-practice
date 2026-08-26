"""Defensive parsing and validation for LLM-generated RCA reports."""

from __future__ import annotations

import json
import math
from typing import Any, Iterable


class StructuredOutputError(ValueError):
    """Raised when model output cannot satisfy the RCA output contract."""


def _iter_json_objects(text: str) -> Iterable[dict[str, Any]]:
    """Yield JSON objects embedded in prose or Markdown without using a greedy regex."""
    decoder = json.JSONDecoder()
    for index, character in enumerate(text):
        if character != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            yield value


def _string_list(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise StructuredOutputError(f"{field} must be a list of non-empty strings")
    return [item.strip() for item in value]


def parse_grounded_report(raw_output: str, known_evidence_ids: set[str]) -> dict[str, Any]:
    """Extract one JSON object and verify that every conclusion cites known evidence."""
    if not isinstance(raw_output, str) or not raw_output.strip():
        raise StructuredOutputError("model output is empty")

    payload = next(_iter_json_objects(raw_output), None)
    if payload is None:
        raise StructuredOutputError("model output does not contain a complete JSON object")

    required = {"summary", "root_cause", "confidence", "evidence_ids", "actions"}
    missing = sorted(required - payload.keys())
    if missing:
        raise StructuredOutputError(f"missing required fields: {missing}")

    for field in ("summary", "root_cause"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise StructuredOutputError(f"{field} must be a non-empty string")

    confidence = payload["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise StructuredOutputError("confidence must be a number between 0 and 1")
    if not math.isfinite(float(confidence)) or not 0 <= float(confidence) <= 1:
        raise StructuredOutputError("confidence must be a number between 0 and 1")

    evidence_ids = _string_list(payload["evidence_ids"], "evidence_ids")
    actions = _string_list(payload["actions"], "actions")
    unknown = sorted(set(evidence_ids) - known_evidence_ids)
    if unknown:
        raise StructuredOutputError(f"unknown evidence ids: {unknown}")

    return {
        "summary": payload["summary"].strip(),
        "root_cause": payload["root_cause"].strip(),
        "confidence": round(float(confidence), 4),
        "evidence_ids": evidence_ids,
        "actions": actions,
    }
