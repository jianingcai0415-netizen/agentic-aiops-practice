"""Deterministic runner for interview-style Python exercises."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class ExerciseCase:
    """One normal or edge case for a callable submission."""

    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    expected: Any = None
    name: str = "case"
    expected_exception: type[BaseException] | None = None


@dataclass(frozen=True)
class Exercise:
    """A named collection of deterministic test cases."""

    exercise_id: str
    cases: tuple[ExerciseCase, ...]


class ExerciseRunner:
    """Run a trusted Python callable and return a JSON-serializable scorecard.

    The runner deliberately accepts an already imported callable instead of
    evaluating source text. Executing arbitrary candidate code requires a
    separate process/container sandbox and is outside this local exercise.
    """

    def run(self, exercise: Exercise, submission: Callable[..., Any]) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        for case in exercise.cases:
            try:
                actual = submission(*case.args, **case.kwargs)
                passed = case.expected_exception is None and actual == case.expected
                error = None
            except Exception as exc:  # noqa: BLE001 - exceptions are part of the scorecard
                actual = None
                passed = case.expected_exception is not None and isinstance(exc, case.expected_exception)
                error = {"type": type(exc).__name__, "message": str(exc)}
            rows.append(
                {
                    "name": case.name,
                    "passed": passed,
                    "expected": case.expected,
                    "actual": actual,
                    "error": error,
                }
            )

        passed_cases = sum(row["passed"] for row in rows)
        return {
            "exercise_id": exercise.exercise_id,
            "passed": passed_cases == len(rows),
            "passed_cases": passed_cases,
            "case_count": len(rows),
            "score": round(passed_cases / len(rows), 4) if rows else 0.0,
            "cases": rows,
        }
