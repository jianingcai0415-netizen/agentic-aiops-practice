import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_INPUT = Path(__file__).with_name("sample_alert.json")
DEFAULT_OUTPUT = Path(__file__).with_name("mock_llm_output.json")


def load_alert(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def validate_alert(alert: dict[str, Any]) -> list[str]:
    required_keys = [
        "metadata",
        "affected_service",
        "metrics_snapshot",
        "trace_evidence",
        "logs_evidence",
        "llm_constraints",
    ]

    errors = []

    for key in required_keys:
        if key not in alert:
            errors.append(f"missing top-level field: {key}")

    metadata = alert.get("metadata", {})
    if not metadata.get("alert_name"):
        errors.append("metadata.alert_name is required")

    if not metadata.get("severity"):
        errors.append("metadata.severity is required")

    metrics = alert.get("metrics_snapshot", {})
    if "current_value" not in metrics:
        errors.append("metrics_snapshot.current_value is required")

    if "threshold" not in metrics:
        errors.append("metrics_snapshot.threshold is required")

    trace = alert.get("trace_evidence", {})
    if not trace.get("trace_id"):
        errors.append("trace_evidence.trace_id is required")

    logs = alert.get("logs_evidence", {})
    if not isinstance(logs.get("top_errors", []), list):
        errors.append("logs_evidence.top_errors must be a list")

    return errors


def estimate_tokens(data: Any) -> int:
    text = json.dumps(data, ensure_ascii=False)
    return max(1, len(text) // 4)


def build_prompt_context(alert: dict[str, Any]) -> dict[str, Any]:
    metadata = alert["metadata"]
    affected = alert["affected_service"]
    metrics = alert["metrics_snapshot"]
    trace = alert["trace_evidence"]
    logs = alert["logs_evidence"]

    return {
        "persona": "You are a senior SRE and Agentic AIOps assistant.",
        "task": "Summarize the alert and infer the most likely root cause using only provided evidence.",
        "context": {
            "alert": {
                "name": metadata["alert_name"],
                "severity": metadata["severity"],
                "status": metadata["status"],
                "starts_at": metadata["starts_at"],
            },
            "affected_service": affected,
            "metrics": {
                "window": metrics["window"],
                "trigger_metric": metrics["trigger_metric"],
                "current_value": metrics["current_value"],
                "threshold": metrics["threshold"],
                "unit": metrics["unit"],
                "qps": metrics["qps"],
                "error_rate": metrics["error_rate"],
            },
            "trace": {
                "trace_id": trace["trace_id"],
                "root_span": trace["root_span"],
                "critical_path": trace["critical_path"],
            },
            "logs": {
                "top_errors": logs["top_errors"],
                "matched_logs": logs["matched_logs"],
            },
        },
        "format": {
            "summary": "string",
            "severity": "critical | warning | info",
            "suspected_service": "string",
            "root_cause": "string",
            "evidence": ["string"],
            "next_steps": ["string"],
            "confidence": "low | medium | high",
            "needs_human_review": "boolean",
        },
        "rules": [
            "Use evidence only.",
            "Do not invent services, logs, metrics, commands, or root causes.",
            "If evidence is insufficient, say insufficient evidence.",
            "Do not recommend destructive operations without human approval.",
        ],
    }


def mock_llm_summary(alert: dict[str, Any]) -> dict[str, Any]:
    metrics = alert["metrics_snapshot"]
    trace = alert["trace_evidence"]
    logs = alert["logs_evidence"]

    top_errors = logs.get("top_errors", [])
    critical_path = trace.get("critical_path", [])

    suspected_service = "unknown"
    root_cause = "insufficient evidence"
    confidence = "low"

    if top_errors:
        suspected_service = top_errors[0].get("service", "unknown")
        root_cause = top_errors[0].get("signature", "unknown error")
        confidence = "high"
    elif critical_path:
        slowest_span = max(
            critical_path,
            key=lambda item: item.get("duration_ms", 0),
        )
        suspected_service = slowest_span.get("service", "unknown")
        root_cause = "slowest span in trace critical path"
        confidence = "medium"

    return {
        "summary": (
            f"{alert['metadata']['alert_name']} is firing. "
            f"{metrics['trigger_metric']}={metrics['current_value']}{metrics['unit']} "
            f"exceeded threshold={metrics['threshold']}{metrics['unit']}."
        ),
        "severity": alert["metadata"]["severity"],
        "suspected_service": suspected_service,
        "root_cause": root_cause,
        "evidence": [
            f"Metric {metrics['trigger_metric']} exceeded threshold.",
            f"Trace id: {trace.get('trace_id')}",
            f"Top error count: {top_errors[0].get('count') if top_errors else 0}",
        ],
        "next_steps": [
            "Query logs by trace_id.",
            "Check Service B inventory database status.",
            "Confirm whether this is a persistent issue before taking recovery action.",
        ],
        "confidence": confidence,
        "needs_human_review": True,
    }


def print_section(title: str, data: Any) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Preview AIOps alert context before sending it to an LLM."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Path to the simulated alert JSON file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path to save mock structured LLM output.",
    )

    args = parser.parse_args()

    alert = load_alert(args.input)
    errors = validate_alert(alert)

    if errors:
        print("Alert JSON validation failed:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    # 这是 Python 中最干净的程序退出方式。它会终止脚本，并将退出码（Exit Code）设为 1（非零代表异常退出）。
    # 这确保了“数据不干净，绝不往下游送”，避免了 AI 因为残缺数据产生幻觉。这是一个经典的 “快速失败（Fail Fast）” 策略

    prompt_context = build_prompt_context(alert)
    mock_output = mock_llm_summary(alert)

    print_section("Validated Alert JSON", alert)
    print_section("Prompt Context For Future LLM", prompt_context)
    print(f"\nEstimated context tokens: {estimate_tokens(prompt_context)}")
    print_section("Mock Structured LLM Output", mock_output)

    save_json(args.output, mock_output)
    print(f"\nSaved mock output to: {args.output}")


if __name__ == "__main__":
    main()
