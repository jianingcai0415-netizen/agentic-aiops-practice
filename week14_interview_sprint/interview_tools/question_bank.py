"""Validated, filterable AIOps interview question bank."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


VALID_DIFFICULTIES = {"basic", "intermediate", "advanced"}


@dataclass(frozen=True)
class Question:
    question_id: str
    domain: str
    difficulty: str
    prompt: str
    key_points: tuple[str, ...]
    evidence_paths: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Question":
        required = {"question_id", "domain", "difficulty", "prompt", "key_points"}
        missing = sorted(required - payload.keys())
        if missing:
            raise ValueError(f"question missing fields: {missing}")
        if payload["difficulty"] not in VALID_DIFFICULTIES:
            raise ValueError(f"unsupported difficulty: {payload['difficulty']}")
        if not isinstance(payload["key_points"], list) or not payload["key_points"]:
            raise ValueError("key_points must be a non-empty list")
        for field in ("question_id", "domain", "prompt"):
            if not isinstance(payload[field], str) or not payload[field].strip():
                raise ValueError(f"{field} must be a non-empty string")
        return cls(
            question_id=payload["question_id"],
            domain=payload["domain"],
            difficulty=payload["difficulty"],
            prompt=payload["prompt"],
            key_points=tuple(str(item) for item in payload["key_points"]),
            evidence_paths=tuple(str(item) for item in payload.get("evidence_paths", [])),
        )


@dataclass(frozen=True)
class QuestionBank:
    questions: tuple[Question, ...]

    @classmethod
    def load(cls, path: Path) -> "QuestionBank":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("question bank root must be a list")
        questions = tuple(Question.from_dict(item) for item in payload)
        ids = [question.question_id for question in questions]
        duplicates = sorted({item for item in ids if ids.count(item) > 1})
        if duplicates:
            raise ValueError(f"duplicate question IDs: {duplicates}")
        return cls(questions=questions)

    @property
    def domains(self) -> set[str]:
        return {question.domain for question in self.questions}

    def filter(self, *, domain: str | None = None, difficulty: str | None = None) -> list[Question]:
        return [
            question for question in self.questions
            if (domain is None or question.domain == domain)
            and (difficulty is None or question.difficulty == difficulty)
        ]
