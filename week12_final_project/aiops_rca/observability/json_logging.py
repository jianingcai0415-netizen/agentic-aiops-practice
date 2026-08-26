"""Structured JSON logs with context propagation across service boundaries."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import json
import logging
import sys
from typing import IO, Iterator


_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_analysis_id: ContextVar[str | None] = ContextVar("analysis_id", default=None)

_STANDARD_RECORD_FIELDS = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module",
    "exc_info", "exc_text", "stack_info", "lineno", "funcName", "created", "msecs",
    "relativeCreated", "thread", "threadName", "processName", "process", "taskName",
}


class JsonLogFormatter(logging.Formatter):
    def __init__(self, service_name: str) -> None:
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "service": self.service_name,
            "event": record.getMessage(),
            "request_id": _request_id.get(),
            "analysis_id": _analysis_id.get(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD_RECORD_FIELDS and key not in payload and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Exception"
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_json_logging(
    service_name: str,
    *,
    level: str = "INFO",
    stream: IO[str] | None = None,
) -> logging.Logger:
    logger = logging.getLogger(service_name)
    logger.handlers.clear()
    logger.setLevel(level.upper())
    logger.propagate = False
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonLogFormatter(service_name))
    logger.addHandler(handler)
    return logger


@contextmanager
def bind_log_context(*, request_id: str | None = None, analysis_id: str | None = None) -> Iterator[None]:
    request_token = _request_id.set(request_id if request_id is not None else _request_id.get())
    analysis_token = _analysis_id.set(analysis_id if analysis_id is not None else _analysis_id.get())
    try:
        yield
    finally:
        _request_id.reset(request_token)
        _analysis_id.reset(analysis_token)
