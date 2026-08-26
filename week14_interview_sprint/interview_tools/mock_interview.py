"""Rubric-based mock interview scoring without subjective total-only grading."""

from __future__ import annotations

from statistics import mean
from typing import Any


def score_mock_interview(answers: list[dict[str, Any]], rubric: dict[str, float]) -> dict[str, Any]:
    if not answers:
        raise ValueError("answers cannot be empty")
    if not rubric or any(weight < 0 for weight in rubric.values()):
        raise ValueError("rubric weights must be non-negative")
    total_weight = sum(rubric.values())
    if total_weight <= 0:
        raise ValueError("rubric weights must sum to a positive value")
    normalized = {name: weight / total_weight for name, weight in rubric.items()}
    dimension_scores: dict[str, float] = {}
    for dimension in rubric:
        values = []
        for answer in answers:
            value = answer.get("scores", {}).get(dimension)
            if not isinstance(value, (int, float)) or not 0 <= value <= 5:
                raise ValueError(f"invalid {dimension} score for {answer.get('question_id')}")
            values.append(float(value))
        dimension_scores[dimension] = round(mean(values), 3)
    weighted = sum(dimension_scores[name] * normalized[name] for name in rubric)
    weak = sorted(dimension_scores, key=lambda name: (dimension_scores[name], name))
    return {
        "question_count": len(answers),
        "dimension_scores": dimension_scores,
        "weighted_score": round(weighted, 3),
        "decision": "ready" if weighted >= 4 else "needs_review",
        "weak_dimensions": [name for name in weak if dimension_scores[name] < 3.5],
        "rubric_weights": normalized,
    }
