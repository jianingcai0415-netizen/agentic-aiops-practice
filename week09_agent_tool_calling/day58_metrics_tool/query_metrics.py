import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CSV = BASE_DIR / "metrics_samples.csv"

DEFAULT_METRICS = [
    "qps",
    "error_rate",
    "p95_latency_seconds",
    "cpu_usage_percent",
    "memory_usage_percent",
]

THRESHOLDS = {
    "error_rate": 0.1,
    "p95_latency_seconds": 1.0,
    "cpu_usage_percent": 85.0,
    "memory_usage_percent": 85.0,
}


def parse_time(value: str) -> datetime:
    """Parse ISO 8601 time string."""
    return datetime.fromisoformat(value)


def load_metric_rows(csv_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    with csv_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        # 这是最方便读取 CSV 的方式。它自动将 CSV 的第一行作为表头（key），后面的每一行作为一个字典（value）。

        for row in reader:
            parsed_row: dict[str, Any] = {
                "timestamp": parse_time(row["timestamp"]),
                "service": row["service"],
            }

            for metric in DEFAULT_METRICS:
                parsed_row[metric] = float(row[metric])

            rows.append(parsed_row)

    return rows


def filter_rows(
    rows: list[dict[str, Any]],
    service: str,
    start: datetime,
    end: datetime,
) -> list[dict[str, Any]]:
    return [
        row
        for row in rows
        if row["service"] == service and start <= row["timestamp"] <= end
    ]


def summarize_metric(rows: list[dict[str, Any]], metric: str) -> dict[str, float | int]:
    values = [float(row[metric]) for row in rows]

    return {
        "count": len(values),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "avg": round(mean(values), 4),
        "latest": round(values[-1], 4),
    }


def build_signals(summary: dict[str, dict[str, float | int]]) -> list[str]:
    signals: list[str] = []

    for metric, threshold in THRESHOLDS.items():
        metric_summary = summary.get(metric)
        if not metric_summary:
            continue

        max_value = float(metric_summary["max"])
        if max_value > threshold:
            signals.append(f"{metric} max={max_value} exceeded threshold={threshold}")

    if not signals:
        signals.append("No metric threshold breached in this time window.")

    return signals


def recommend_next_tools(signals: list[str]) -> list[str]:
    joined = " ".join(signals)

    if "No metric threshold breached" in joined:
        return ["search_error_logs_if_alert_still_firing", "expand_time_window"]

    next_tools = ["search_error_logs"]

    if "cpu_usage_percent" in joined or "memory_usage_percent" in joined:
        next_tools.append("query_deployments")

    if "p95_latency_seconds" in joined or "error_rate" in joined:
        next_tools.append("query_deployments")

    return list(dict.fromkeys(next_tools))
    # dict.fromkeys(iterable, value=None) 是字典类的一个类方法。它接收一个可迭代对象（比如你的 next_tools 列表），
    # 并生成一个新的字典。列表里的每一个元素都会变成字典的键（Key），值统一默认为 None；达到去重效果


def query_metrics(
    service: str,
    start: str,
    end: str,
    metrics: list[str] | None = None,
    csv_path: Path = DEFAULT_CSV,
) -> dict[str, Any]:
    start_time = parse_time(start)
    end_time = parse_time(end)
    selected_metrics = metrics or DEFAULT_METRICS

    rows = load_metric_rows(csv_path)
    matched_rows = filter_rows(rows, service, start_time, end_time)

    if not matched_rows:
        return {
            "tool_name": "query_metrics",
            "status": "no_data",
            "service": service,
            "data_source": str(csv_path),
            "time_window": {
                "start": start,
                "end": end,
            },
            "summary": {},
            "signals": ["No metric records matched the given service and time window."],
            "next_recommended_tools": [
                "check_service_name",
                "expand_time_window",
            ],
        }

    summary = {
        metric: summarize_metric(matched_rows, metric)
        for metric in selected_metrics
        if metric in DEFAULT_METRICS
    }

    signals = build_signals(summary)

    return {
        "tool_name": "query_metrics",
        "status": "ok",
        "service": service,
        "data_source": str(csv_path),
        "time_window": {
            "start": start,
            "end": end,
        },
        "sample_count": len(matched_rows),
        "summary": summary,
        "signals": signals,
        "next_recommended_tools": recommend_next_tools(signals),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Query local AIOps metric samples.")
    parser.add_argument("--service", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--metrics", nargs="*", default=None)

    args = parser.parse_args()

    result = query_metrics(
        service=args.service,
        start=args.start,
        end=args.end,
        metrics=args.metrics,
        csv_path=args.csv,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
