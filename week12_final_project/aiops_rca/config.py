"""Environment-driven settings for the local, reproducible RCA demo."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping


PROJECT_DIR = Path(__file__).resolve().parents[1]
REQUIRED_DATA_FILES = {
    "alerts.json",
    "metrics.json",
    "logs.json",
    "deployments.json",
    "topology.json",
    "history_cases.json",
}


class ConfigurationError(ValueError):
    """Raised when a runtime setting cannot produce a safe RCA process."""


def _positive_int(value: str, name: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer, got {value!r}") from exc
    if parsed <= 0:
        raise ConfigurationError(f"{name} must be greater than zero")
    return parsed


def _ratio(value: str, name: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a number, got {value!r}") from exc
    if not 0 < parsed <= 1:
        raise ConfigurationError(f"{name} must be within (0, 1]")
    return parsed


def _positive_float(value: str, name: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a number, got {value!r}") from exc
    if parsed <= 0:
        raise ConfigurationError(f"{name} must be greater than zero")
    return parsed


@dataclass(frozen=True)
class Settings:
    """Runtime configuration kept separate from RCA business logic."""

    data_dir: Path
    report_dir: Path
    metrics_window_minutes: int = 10
    logs_window_minutes: int = 10
    deployment_lookback_hours: int = 24
    latency_threshold_seconds: float = 1.0
    error_rate_threshold: float = 0.1
    max_top_errors: int = 5
    max_result_records: int = 500
    tool_timeout_seconds: float = 5.0
    tool_max_retries: int = 1
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"
    llm_base_url: str = "https://api.openai.com"
    llm_model: str = "gpt-4.1-mini"
    llm_api_key: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.metrics_window_minutes <= 0 or self.logs_window_minutes <= 0:
            raise ConfigurationError("metric and log windows must be greater than zero")
        if self.deployment_lookback_hours <= 0:
            raise ConfigurationError("deployment lookback must be greater than zero")
        if self.latency_threshold_seconds <= 0:
            raise ConfigurationError("latency threshold must be greater than zero")
        if not 0 < self.error_rate_threshold <= 1:
            raise ConfigurationError("error rate threshold must be within (0, 1]")
        if self.max_top_errors <= 0 or self.max_result_records <= 0:
            raise ConfigurationError("result limits must be greater than zero")
        if self.tool_timeout_seconds <= 0 or self.tool_max_retries < 0:
            raise ConfigurationError("tool timeout must be positive and retries cannot be negative")
        if not 1 <= self.api_port <= 65535:
            raise ConfigurationError("api_port must be within 1..65535")
        data_dir = self.data_dir.expanduser().resolve()
        report_dir = self.report_dir.expanduser().resolve()
        object.__setattr__(self, "data_dir", data_dir)
        object.__setattr__(self, "report_dir", report_dir)
        if report_dir.exists() and not report_dir.is_dir():
            raise ConfigurationError(f"report_dir must be a directory: {report_dir}")
        report_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(
        cls,
        env: Mapping[str, str] | None = None,
        *,
        validate_data_files: bool = True,
    ) -> "Settings":
        source = os.environ if env is None else env
        settings = cls(
            data_dir=Path(source.get("AIOPS_DATA_DIR", str(PROJECT_DIR / "data"))).expanduser(),
            report_dir=Path(source.get("AIOPS_REPORT_DIR", str(PROJECT_DIR / "reports"))).expanduser(),
            metrics_window_minutes=_positive_int(source.get("AIOPS_METRICS_WINDOW_MINUTES", "10"), "AIOPS_METRICS_WINDOW_MINUTES"),
            logs_window_minutes=_positive_int(source.get("AIOPS_LOGS_WINDOW_MINUTES", "10"), "AIOPS_LOGS_WINDOW_MINUTES"),
            deployment_lookback_hours=_positive_int(source.get("AIOPS_DEPLOYMENT_LOOKBACK_HOURS", "24"), "AIOPS_DEPLOYMENT_LOOKBACK_HOURS"),
            latency_threshold_seconds=_positive_float(source.get("AIOPS_LATENCY_THRESHOLD_SECONDS", "1.0"), "AIOPS_LATENCY_THRESHOLD_SECONDS"),
            error_rate_threshold=_ratio(source.get("AIOPS_ERROR_RATE_THRESHOLD", "0.1"), "AIOPS_ERROR_RATE_THRESHOLD"),
            max_top_errors=_positive_int(source.get("AIOPS_MAX_TOP_ERRORS", "5"), "AIOPS_MAX_TOP_ERRORS"),
            max_result_records=_positive_int(source.get("AIOPS_MAX_RESULT_RECORDS", "500"), "AIOPS_MAX_RESULT_RECORDS"),
            tool_timeout_seconds=_positive_float(source.get("AIOPS_TOOL_TIMEOUT_SECONDS", "5"), "AIOPS_TOOL_TIMEOUT_SECONDS"),
            tool_max_retries=int(source.get("AIOPS_TOOL_MAX_RETRIES", "1")),
            api_host=source.get("AIOPS_API_HOST", "127.0.0.1"),
            api_port=_positive_int(source.get("AIOPS_API_PORT", "8000"), "AIOPS_API_PORT"),
            log_level=source.get("AIOPS_LOG_LEVEL", "INFO").upper(),
            llm_base_url=source.get("AIOPS_LLM_BASE_URL", "https://api.openai.com"),
            llm_model=source.get("AIOPS_LLM_MODEL", "gpt-4.1-mini"),
            llm_api_key=source.get("AIOPS_LLM_API_KEY") or None,
        )
        if validate_data_files:
            settings.validate_data_source()
        return settings

    def validate_data_source(self) -> None:
        if not self.data_dir.is_dir():
            raise ConfigurationError(f"AIOPS_DATA_DIR does not exist: {self.data_dir}")
        missing = sorted(name for name in REQUIRED_DATA_FILES if not (self.data_dir / name).is_file())
        if missing:
            raise ConfigurationError(f"AIOPS_DATA_DIR is missing required files: {', '.join(missing)}")

    def redacted_dict(self) -> dict[str, object]:
        """Return diagnostics safe for logs and support bundles."""
        payload = asdict(self)
        payload["data_dir"] = str(self.data_dir)
        payload["report_dir"] = str(self.report_dir)
        payload["llm_api_key"] = "***REDACTED***" if self.llm_api_key else None
        return payload


def load_settings() -> Settings:
    """Compatibility entry point used by the CLI and Uvicorn import path."""

    return Settings.from_env()
