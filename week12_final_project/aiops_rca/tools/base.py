"""Shared reliability envelope for every external evidence tool."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter, sleep as default_sleep
from typing import Any, Callable, Generic, TypeVar


T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 1
    backoff_seconds: float = 0.05

    def __post_init__(self) -> None:
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative")
        if self.backoff_seconds < 0:
            raise ValueError("backoff_seconds cannot be negative")


@dataclass
class ToolResult(Generic[T]):
    source: str
    status: str
    data: T | None
    duration_ms: float
    attempts: int
    record_count: int = 0
    truncated: bool = False
    error_type: str | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.status in {"ok", "empty", "partial"}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def audit(self) -> dict[str, Any]:
        payload = self.to_dict()
        payload.pop("data", None)
        return payload


def _record_count(data: Any) -> int:
    if data is None:
        return 0
    if isinstance(data, (list, tuple, set, dict)):
        return len(data)
    return 1


def execute_with_retry(
    operation: Callable[[], T],
    *,
    source: str,
    policy: RetryPolicy | None = None,
    sleep: Callable[[float], None] = default_sleep,
) -> ToolResult[T]:
    """Run a tool call and contain failures inside a machine-readable result."""
    active_policy = policy or RetryPolicy()
    started = perf_counter()
    attempts = active_policy.max_retries + 1
    for attempt in range(1, attempts + 1):
        try:
            data = operation()
        except Exception as exc:
            if attempt < attempts:
                sleep(active_policy.backoff_seconds * (2 ** (attempt - 1)))
                continue
            message = str(exc).replace("\n", " ")[:300]
            return ToolResult(
                source=source,
                status="timeout" if isinstance(exc, TimeoutError) else "error",
                data=None,
                duration_ms=round((perf_counter() - started) * 1000, 3),
                attempts=attempt,
                error_type=type(exc).__name__,
                error=message,
            )
        count = _record_count(data)
        return ToolResult(
            source=source,
            status="ok" if count else "empty",
            data=data,
            duration_ms=round((perf_counter() - started) * 1000, 3),
            attempts=attempt,
            record_count=count,
        )
    raise AssertionError("unreachable retry state")
