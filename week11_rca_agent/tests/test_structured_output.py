import json

import pytest

from rca_core.llm_provider import OpenAICompatibleProvider, ProviderConfig
from rca_core.reporting import build_grounded_prompt
from rca_core.structured_output import StructuredOutputError, parse_grounded_report


def test_parser_extracts_markdown_wrapped_grounded_json() -> None:
    raw = """分析如下：
```json
{"summary":"数据库锁等待","root_cause":"mysql_inventory","confidence":0.86,
 "evidence_ids":["log:service_b:1"],"actions":["检查长事务"]}
```
"""

    result = parse_grounded_report(raw, {"log:service_b:1"})

    assert result["root_cause"] == "mysql_inventory"
    assert result["confidence"] == 0.86


def test_parser_rejects_evidence_id_not_present_in_context() -> None:
    raw = json.dumps(
        {
            "summary": "invented",
            "root_cause": "redis",
            "confidence": 0.9,
            "evidence_ids": ["fake:1"],
            "actions": ["restart redis"],
        }
    )

    with pytest.raises(StructuredOutputError, match="unknown evidence"):
        parse_grounded_report(raw, {"metric:service_a"})


def test_grounded_prompt_separates_current_evidence_from_history() -> None:
    alert = {"alert_id": "A-1", "service": "service_a", "starts_at": "2026-08-15T10:00:00Z"}
    evidence = {
        "items": [
            {"id": "log:1", "source": "log", "service": "service_b", "summary": "DB timeout", "details": {}},
            {"id": "history:1", "source": "history", "service": "service_b", "summary": "old case", "details": {}},
        ]
    }
    candidates = [{"service": "service_b", "confidence": 0.8, "evidence_ids": ["log:1"]}]

    prompt = build_grounded_prompt(alert, evidence, candidates)

    assert "CURRENT INCIDENT EVIDENCE" in prompt
    assert "HISTORICAL REFERENCES" in prompt
    assert "log:1" in prompt
    assert "不得把历史案例" in prompt


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self) -> dict:
        return self._payload


class _FakeSession:
    def __init__(self) -> None:
        self.calls = 0

    def post(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return _FakeResponse(500, {"error": "temporary"})
        return _FakeResponse(
            200,
            {
                "id": "resp-1",
                "model": "deepseek-chat",
                "choices": [{"message": {"content": '{"summary":"ok"}'}}],
                "usage": {"total_tokens": 42},
            },
        )


def test_provider_retries_retryable_server_error() -> None:
    session = _FakeSession()
    provider = OpenAICompatibleProvider(
        ProviderConfig(
            base_url="https://api.example.test",
            api_key="secret",
            model="deepseek-chat",
            timeout_seconds=2,
            max_retries=2,
        ),
        session=session,
        sleep=lambda _: None,
    )

    response = provider.complete("diagnose")

    assert response.content == '{"summary":"ok"}'
    assert response.attempts == 2
    assert session.calls == 2
