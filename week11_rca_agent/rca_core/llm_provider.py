"""Small OpenAI-compatible client with timeout, retry, and safe error handling."""

from __future__ import annotations

from dataclasses import dataclass
import os
import time
from typing import Any, Callable

import requests


class ProviderError(RuntimeError):
    """Raised when the remote model provider cannot return a usable completion."""


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    api_key: str
    model: str
    timeout_seconds: float = 30.0
    max_retries: int = 2
    temperature: float = 0.0

    def __post_init__(self) -> None:
        if not self.base_url.startswith(("http://", "https://")):
            raise ValueError("base_url must start with http:// or https://")
        if not self.api_key.strip():
            raise ValueError("api_key cannot be empty")
        if not self.model.strip():
            raise ValueError("model cannot be empty")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative")
        if not 0 <= self.temperature <= 2:
            raise ValueError("temperature must be between 0 and 2")

    @classmethod
    def from_env(cls) -> "ProviderConfig":
        """Build a provider config shared by OpenAI, DeepSeek, and compatible gateways."""
        api_key = os.getenv("LLM_API_KEY", "")
        if not api_key:
            raise ProviderError("missing LLM_API_KEY environment variable")
        return cls(
            base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com"),
            api_key=api_key,
            model=os.getenv("LLM_MODEL", "gpt-4.1-mini"),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
        )


@dataclass(frozen=True)
class ProviderResponse:
    content: str
    model: str
    usage: dict[str, Any]
    attempts: int
    request_id: str | None


class OpenAICompatibleProvider:
    """Call ``/v1/chat/completions`` without coupling the RCA core to one vendor SDK."""

    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        config: ProviderConfig,
        *,
        session: Any | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()
        self.sleep = sleep

    def complete(self, prompt: str, *, system_prompt: str | None = None) -> ProviderResponse:
        if not prompt.strip():
            raise ValueError("prompt cannot be empty")

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "response_format": {"type": "json_object"},
        }
        endpoint = f"{self.config.base_url.rstrip('/')}/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.config.api_key}", "Content-Type": "application/json"}

        last_error = "unknown provider failure"
        total_attempts = self.config.max_retries + 1
        for attempt in range(1, total_attempts + 1):
            try:
                response = self.session.post(
                    endpoint,
                    headers=headers,
                    json=payload,
                    timeout=self.config.timeout_seconds,
                )
            except requests.RequestException as exc:
                last_error = f"network error: {type(exc).__name__}"
                if attempt < total_attempts:
                    self.sleep(0.25 * (2 ** (attempt - 1)))
                    continue
                raise ProviderError(f"LLM request failed after {attempt} attempts: {last_error}") from exc

            if response.status_code in self.RETRYABLE_STATUS_CODES and attempt < total_attempts:
                last_error = f"retryable HTTP {response.status_code}"
                self.sleep(0.25 * (2 ** (attempt - 1)))
                continue
            if not 200 <= response.status_code < 300:
                raise ProviderError(f"LLM provider returned HTTP {response.status_code}")

            try:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderError("LLM provider response does not match chat-completions schema") from exc
            if not isinstance(content, str) or not content.strip():
                raise ProviderError("LLM provider returned empty content")
            return ProviderResponse(
                content=content,
                model=str(data.get("model", self.config.model)),
                usage=data.get("usage", {}) if isinstance(data.get("usage", {}), dict) else {},
                attempts=attempt,
                request_id=str(data["id"]) if data.get("id") is not None else None,
            )

        raise ProviderError(f"LLM request failed: {last_error}")
