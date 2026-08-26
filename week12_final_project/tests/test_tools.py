from datetime import datetime

from aiops_rca.tools import (
    DeploymentTool,
    HistoryTool,
    JsonEvidenceStore,
    LogTool,
    MetricsTool,
    TopologyTool,
)
from aiops_rca.tools.base import RetryPolicy, execute_with_retry


def build_tools(settings):
    store = JsonEvidenceStore(settings.data_dir)
    return (
        MetricsTool(store, settings),
        LogTool(store, settings),
        DeploymentTool(store),
        TopologyTool(store),
        HistoryTool(store),
    )


def test_metrics_tool_returns_golden_signals(settings):
    metrics, *_ = build_tools(settings)

    result = metrics.query("service_b")

    assert result["status"] == "ok"
    assert {"error_rate_breached", "latency_breached"}.issubset(result["signals"])
    assert result["summary"]["p95_latency_seconds"] == 4.4


def test_log_tool_aggregates_error_signature_and_keeps_sample(settings):
    _, logs, *_ = build_tools(settings)

    result = logs.query(
        "service_b",
        datetime.fromisoformat("2026-08-15T10:00:00"),
        datetime.fromisoformat("2026-08-15T10:11:00"),
    )

    assert result["matched_count"] == 3
    assert result["top_errors"][0]["error_signature"] == "SQLLockTimeout: inventory table locked"
    assert result["top_errors"][0]["sample_log"]["trace_id"]


def test_deployment_tool_marks_release_close_to_alert(settings):
    *_, deployments, _topology, _history = build_tools(settings)

    result = deployments.query(
        "service_b",
        datetime.fromisoformat("2026-08-14T10:00:00"),
        datetime.fromisoformat("2026-08-15T10:10:00"),
        datetime.fromisoformat("2026-08-15T10:05:00"),
    )

    assert result["deployments"][0]["version"] == "v2.3.0"
    assert result["deployments"][0]["causality_hint"] == "high"


def test_topology_tool_returns_downstream_chain_without_duplicates(settings):
    *_, topology, _history = build_tools(settings)

    assert topology.downstream_chain("service_a") == ["service_b", "mysql_inventory"]
    assert topology.describe("service_a")["upstream_callers"] == ["api_gateway", "frontend_app"]


def test_history_tool_filters_cases_by_impacted_services(settings):
    *_, history = build_tools(settings)

    cases = history.query(["service_a", "service_b"])

    assert [case["case_id"] for case in cases] == ["INC-102"]


def test_tool_execution_retries_timeout_and_returns_audit_metadata():
    attempts = 0

    def operation():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise TimeoutError("temporary timeout")
        return {"value": 42}

    result = execute_with_retry(operation, source="metrics", policy=RetryPolicy(max_retries=2), sleep=lambda _: None)

    assert result.status == "ok"
    assert result.data == {"value": 42}
    assert result.attempts == 2
    assert result.duration_ms >= 0


def test_tool_execution_contains_failure_instead_of_crashing_agent():
    def operation():
        raise OSError("disk is unavailable")

    result = execute_with_retry(operation, source="logs", policy=RetryPolicy(max_retries=1), sleep=lambda _: None)

    assert result.status == "error"
    assert result.error_type == "OSError"
    assert result.attempts == 2
    assert result.data is None


def test_tool_execution_classifies_final_timeout():
    result = execute_with_retry(
        lambda: (_ for _ in ()).throw(TimeoutError("prometheus timeout")),
        source="metrics",
        policy=RetryPolicy(max_retries=0),
    )

    assert result.status == "timeout"
    assert result.error_type == "TimeoutError"


def test_metrics_production_entrypoint_returns_tool_result(settings):
    metrics, *_ = build_tools(settings)

    result = metrics.execute("service_b")

    assert result.ok is True
    assert result.source == "metrics:service_b"
    assert result.data["signals"]
    assert result.attempts == 1
