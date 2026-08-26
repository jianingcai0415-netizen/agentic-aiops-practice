import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = BASE_DIR / "examples"


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def build_case(case_dir: Path, alert: dict, metrics: dict, logs: dict) -> None:
    save_json(case_dir / "alert.json", alert)
    save_json(case_dir / "metrics_summary.json", metrics)
    save_json(case_dir / "compressed_log_evidence.json", logs)


def main() -> None:
    build_case(
        EXAMPLES_DIR / "01_true_positive_db_timeout",
        alert={
            "alert_name": "HighLatency",
            "service": "service_a",
            "severity": "critical",
            "starts_at": "2026-08-22T10:05:00+08:00",
            "metric": "p95_latency_seconds",
            "value": 2.8,
            "threshold": 1.0,
        },
        metrics={
            "qps": 42.5,
            "error_rate": 0.18,
            "p95_latency_seconds": 2.8,
            "suspected_endpoint": "/api/order",
        },
        logs={
            "compression_strategy": "time_window + error_filter + top_n",
            "top_errors": [
                {
                    "evidence_id": "log_top_1",
                    "error_signature": "service_b:inventory_db_lookup_failed:Inventory database timeout.",
                    "count": 23,
                    "last_seen": "2026-08-22T10:05:12+08:00",
                    "services": ["service_b"],
                    "events": ["inventory_db_lookup_failed"],
                    "example_trace_id": "trace-db-timeout-001",
                    "example_message": "Inventory database timeout.",
                }
            ],
        },
    )

    build_case(
        EXAMPLES_DIR / "02_evidence_missing_cpu_spike",
        alert={
            "alert_name": "HighCPU",
            "service": "service_a",
            "severity": "warning",
            "starts_at": "2026-08-22T11:20:00+08:00",
            "metric": "cpu_usage_percent",
            "value": 92.4,
            "threshold": 85.0,
        },
        metrics={
            "cpu_usage_percent": 92.4,
            "qps": 38.2,
            "error_rate": 0.0,
            "p95_latency_seconds": 0.18,
        },
        logs={
            "compression_strategy": "time_window + error_filter + top_n",
            "top_errors": [],
            "grounding_rule": "No error log evidence found. LLM must not invent root cause.",
        },
    )

    build_case(
        EXAMPLES_DIR / "03_cascading_failure",
        alert={
            "alert_name": "ErrorRateSpike",
            "service": "service_a",
            "severity": "critical",
            "starts_at": "2026-08-22T14:30:00+08:00",
            "metric": "http_5xx_error_rate",
            "value": 0.35,
            "threshold": 0.1,
        },
        metrics={
            "qps": 55.0,
            "error_rate": 0.35,
            "p95_latency_seconds": 3.4,
            "affected_endpoints": ["/api/order", "/api/payment", "/api/cart"],
        },
        logs={
            "compression_strategy": "time_window + error_filter + top_n",
            "top_errors": [
                {
                    "evidence_id": "log_top_1",
                    "error_signature": "service_b:inventory_service_unavailable:Connection refused.",
                    "count": 86,
                    "last_seen": "2026-08-22T14:30:42+08:00",
                    "services": ["service_b"],
                    "events": ["inventory_service_unavailable"],
                    "example_trace_id": "trace-cascade-001",
                    "example_message": "Connection refused while calling inventory database.",
                },
                {
                    "evidence_id": "log_top_2",
                    "error_signature": "service_a:order_failed:Downstream service_b failed.",
                    "count": 64,
                    "last_seen": "2026-08-22T14:30:45+08:00",
                    "services": ["service_a"],
                    "events": ["order_failed"],
                    "example_trace_id": "trace-cascade-001",
                    "example_message": "Order failed because downstream service_b failed.",
                },
            ],
        },
    )

    print(f"Examples saved to: {EXAMPLES_DIR}")


if __name__ == "__main__":
    main()
