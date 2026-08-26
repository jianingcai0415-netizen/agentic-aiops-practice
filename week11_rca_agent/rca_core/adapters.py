"""Resilient local evidence adapters used by the Week11 RCA collector."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, Generic, TypeVar


T = TypeVar("T")


@dataclass
class AdapterResult(Generic[T]):
    source: str
    status: str
    data: T
    record_count: int
    duration_ms: float
    error: str | None = None

    def audit(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("data", None)
        return payload


class JsonEvidenceAdapter:
    """Load one JSON source and convert filesystem errors into structured status."""

    def __init__(self, source: str, path: Path, empty_factory: Callable[[], T]) -> None:
        self.source = source
        self.path = path
        self.empty_factory = empty_factory

    def load(self) -> AdapterResult[T]:
        started = perf_counter()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            count = len(data) if hasattr(data, "__len__") else 1
            status = "ok" if count else "empty"
            return AdapterResult(
                source=self.source,
                status=status,
                data=data,
                record_count=count,
                duration_ms=round((perf_counter() - started) * 1000, 3),
            )
        except FileNotFoundError:
            error = f"file not found: {self.path}"
        except json.JSONDecodeError as exc:
            error = f"invalid JSON at line {exc.lineno}, column {exc.colno}: {self.path}"
        except OSError as exc:
            error = f"cannot read {self.path}: {exc}"
        return AdapterResult(
            source=self.source,
            status="unavailable",
            data=self.empty_factory(),
            record_count=0,
            duration_ms=round((perf_counter() - started) * 1000, 3),
            error=error,
        )


def build_local_adapters(data_dir: Path) -> dict[str, JsonEvidenceAdapter[Any]]:
    return {
        "metrics": JsonEvidenceAdapter("metrics", data_dir / "metrics.json", dict),
        "logs": JsonEvidenceAdapter("logs", data_dir / "logs.json", list),
        "deployments": JsonEvidenceAdapter("deployments", data_dir / "deployments.json", list),
        "topology": JsonEvidenceAdapter("topology", data_dir / "topology.json", dict),
        "history": JsonEvidenceAdapter("history", data_dir / "history_cases.json", list),
        "traces": JsonEvidenceAdapter("traces", data_dir / "traces.json", list),
    }
