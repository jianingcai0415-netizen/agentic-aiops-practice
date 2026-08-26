import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DEPLOYMENTS_FILE = BASE_DIR / "deployments.json"

MAX_WINDOW_HOURS = 168


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def load_deployments(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise TypeError("deployments.json must be a JSON array.")

    return data


def service_matches(record: dict[str, Any], service: str) -> bool:
    return service == "all" or record.get("service") == service


def deployment_overlaps_window(
    record: dict[str, Any],
    start_time: datetime,
    end_time: datetime,
) -> bool:
    deploy_start = parse_time(record["deploy_start_time"])
    deploy_end = parse_time(record["deploy_end_time"])

    return deploy_start <= end_time and deploy_end >= start_time


def minutes_before_alert(
    record: dict[str, Any],
    alert_time: datetime | None,
) -> float | None:
    if alert_time is None:
        return None

    deploy_end = parse_time(record["deploy_end_time"])
    return round((alert_time - deploy_end).total_seconds() / 60, 2)


def assess_causality(
    record: dict[str, Any],
    minutes_delta: float | None,
) -> dict[str, str]:
    status = record.get("status")
    risk_level = record.get("risk_level")
    change_type = record.get("change_type")

    if status in {"failed", "rolling_back"}:
        return {
            "level": "high",
            "reason": "Deployment status indicates failure or rollback.",
        }

    if minutes_delta is None:
        return {
            "level": "unknown",
            "reason": "No alert_time provided, cannot compare deployment and alert time.",
        }

    if 0 <= minutes_delta <= 30:
        return {
            "level": "high",
            "reason": "Deployment finished within 30 minutes before alert.",
        }

    if 30 < minutes_delta <= 360:
        return {
            "level": "medium",
            "reason": "Deployment happened within 6 hours before alert.",
        }

    if risk_level == "high" or change_type in {"db_schema_change", "config_change"}:
        return {
            "level": "medium",
            "reason": "Deployment is risky even though it is not very close to alert time.",
        }

    return {
        "level": "low",
        "reason": "Deployment is far from alert time or low risk.",
    }


def build_deployment_result(
    record: dict[str, Any],
    alert_time: datetime | None,
) -> dict[str, Any]:
    delta = minutes_before_alert(record, alert_time)
    causality = assess_causality(record, delta)

    return {
        "service": record.get("service"),
        "version": record.get("version"),
        "previous_version": record.get("previous_version"),
        "git_commit": record.get("git_commit"),
        "change_type": record.get("change_type"),
        "deploy_start_time": record.get("deploy_start_time"),
        "deploy_end_time": record.get("deploy_end_time"),
        "status": record.get("status"),
        "operator": record.get("operator"),
        "summary": record.get("summary"),
        "risk_level": record.get("risk_level"),
        "rollback_version": record.get("rollback_version"),
        "pipeline_url": record.get("pipeline_url"),
        "minutes_before_alert": delta,
        "causality_hint": causality,
    }


def sort_deployments(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    risk_order = {
        "high": 0,
        "medium": 1,
        "low": 2,
        "unknown": 3,
    }

    return sorted(
        records,
        key=lambda item: (
            risk_order.get(item["causality_hint"]["level"], 9),
            (
                abs(item["minutes_before_alert"])
                if item["minutes_before_alert"] is not None
                else 999999
            ),
        ),
        # 两层排序，第一层是风险等级，第二层是绝对时间
    )


def build_signals(deployments: list[dict[str, Any]]) -> list[str]:
    if not deployments:
        return ["No deployment records found in the selected time window."]

    signals: list[str] = []

    for deployment in deployments:
        service = deployment["service"]
        version = deployment["version"]
        status = deployment["status"]
        causality_level = deployment["causality_hint"]["level"]
        reason = deployment["causality_hint"]["reason"]

        signals.append(
            f"{service} {version} status={status}, causality={causality_level}: {reason}"
        )

    return signals


def build_next_recommended_tools(deployments: list[dict[str, Any]]) -> list[str]:
    if not deployments:
        return ["query_metrics", "search_error_logs"]

    first = deployments[0]

    if first["causality_hint"]["level"] in {"high", "medium"}:
        return [
            "search_error_logs",
            "query_metrics",
            "query_dependencies",
        ]

    return [
        "query_metrics",
        "search_error_logs",
    ]


def query_deployments(
    service: str,
    start: str,
    end: str,
    alert_time: str | None = None,
    deployments_file: Path = DEFAULT_DEPLOYMENTS_FILE,
) -> dict[str, Any]:
    try:
        start_time = parse_time(start)
        end_time = parse_time(end)
        parsed_alert_time = parse_time(alert_time) if alert_time else None
    except ValueError as exc:
        return {
            "tool_name": "query_deployments",
            "status": "error",
            "error_type": "invalid_time_format",
            "message": str(exc),
            "hint": "Use ISO 8601 format, for example 2026-08-22T10:00:00+08:00.",
        }

    if end_time < start_time:
        return {
            "tool_name": "query_deployments",
            "status": "error",
            "error_type": "invalid_time_window",
            "message": "end must be greater than or equal to start.",
        }

    window_hours = (end_time - start_time).total_seconds() / 3600
    if window_hours > MAX_WINDOW_HOURS:
        return {
            "tool_name": "query_deployments",
            "status": "error",
            "error_type": "time_window_too_large",
            "message": f"Query window is {window_hours:.1f} hours, max is {MAX_WINDOW_HOURS} hours.",
            "hint": "Deployment queries may look back longer than logs, but should still stay bounded.",
        }

    if not deployments_file.exists():
        return {
            "tool_name": "query_deployments",
            "status": "error",
            "error_type": "deployments_file_not_found",
            "message": f"File not found: {deployments_file}",
        }

    try:
        records = load_deployments(deployments_file)
    except (json.JSONDecodeError, ValueError) as exc:
        return {
            "tool_name": "query_deployments",
            "status": "error",
            "error_type": "invalid_deployments_file",
            "message": str(exc),
        }

    matched_records = [
        record
        for record in records
        if service_matches(record, service)
        and deployment_overlaps_window(record, start_time, end_time)
    ]

    deployments = [
        build_deployment_result(record, parsed_alert_time) for record in matched_records
    ]
    deployments = sort_deployments(deployments)

    return {
        "tool_name": "query_deployments",
        "status": "ok" if deployments else "no_data",
        "service": service,
        "data_source": str(deployments_file),
        "time_window": {
            "start": start,
            "end": end,
            "window_hours": round(window_hours, 2),
        },
        "alert_time": alert_time,
        "matched_count": len(deployments),
        "deployments": deployments,
        "signals": build_signals(deployments),
        "next_recommended_tools": build_next_recommended_tools(deployments),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query deployment records for AIOps Agent."
    )
    parser.add_argument("--service", required=True, help="Service name, or all.")
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--alert-time", default=None)
    parser.add_argument(
        "--deployments-file", type=Path, default=DEFAULT_DEPLOYMENTS_FILE
    )

    args = parser.parse_args()

    result = query_deployments(
        service=args.service,
        start=args.start,
        end=args.end,
        alert_time=args.alert_time,
        deployments_file=args.deployments_file,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
