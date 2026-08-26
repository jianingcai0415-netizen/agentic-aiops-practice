import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = [
    "alert_name",
    "service",
    "severity",
    "starts_at",
    "metric",
    "value",
    "threshold",
]

VALID_SEVERITIES = {"critical", "warning", "info"}
VALID_STATUSES = {"pending", "firing", "resolved"}


def load_alert(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def parse_iso_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_required_fields(alert: dict[str, Any]) -> list[str]:
    errors = []

    for field in REQUIRED_FIELDS:
        if field not in alert:
            errors.append(f"missing required field: {field}")
        elif alert[field] in ("", None):  # 空和None两个符合一个就是true
            errors.append(f"empty required field: {field}")

    return errors


def validate_field_types(alert: dict[str, Any]) -> list[str]:
    errors = []

    if "alert_name" in alert and not isinstance(alert["alert_name"], str):
        errors.append("alert_name must be a string")

    if "service" in alert and not isinstance(alert["service"], str):
        errors.append("service must be a string")

    if "severity" in alert and alert["severity"] not in VALID_SEVERITIES:
        errors.append(f"severity must be one of: {sorted(VALID_SEVERITIES)}")

    if "status" in alert and alert["status"] not in VALID_STATUSES:
        errors.append(f"status must be one of: {sorted(VALID_STATUSES)}")

    if "value" in alert and not isinstance(alert["value"], (int, float)):
        errors.append("value must be a number")

    if "threshold" in alert and not isinstance(alert["threshold"], (int, float)):
        errors.append("threshold must be a number")

    if "starts_at" in alert:
        try:
            parse_iso_time(alert["starts_at"])
        except ValueError:
            errors.append("starts_at must be a valid ISO 8601 datetime")

    return errors


def validate_alert(alert: dict[str, Any]) -> list[str]:
    errors = []
    errors.extend(validate_required_fields(alert))
    errors.extend(validate_field_types(alert))
    return errors


def build_diagnosis_scope(alert: dict[str, Any]) -> dict[str, Any]:
    starts_at = parse_iso_time(alert["starts_at"])
    time_window = alert.get("time_window", {})
    lookback_minutes = time_window.get("lookback_minutes", 5)

    return {
        "space_anchor": alert["service"],
        "time_anchor": starts_at.isoformat(),
        "semantic_anchor": alert["alert_name"],
        "metric_anchor": alert["metric"],
        "lookback_minutes": lookback_minutes,
        "current_value": alert["value"],
        "threshold": alert["threshold"],
        "severity": alert["severity"],
        "suggested_first_steps": [
            f"query metrics for service={alert['service']}",
            f"query traces around starts_at={starts_at.isoformat()}",
            f"query logs for service={alert['service']} in last {lookback_minutes} minutes",
        ],
    }


def print_alert_summary(alert: dict[str, Any]) -> None:
    print("=" * 80)
    print("Alert Summary")
    print("=" * 80)
    print(f"alert_name : {alert['alert_name']}")
    print(f"service    : {alert['service']}")
    print(f"severity   : {alert['severity']}")
    print(f"status     : {alert.get('status', '-')}")
    print(f"starts_at  : {alert['starts_at']}")
    print(f"metric     : {alert['metric']}")
    print(f"value      : {alert['value']} {alert.get('unit', '')}")
    print(f"threshold  : {alert['threshold']} {alert.get('unit', '')}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read and validate an AIOps alert JSON file."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).with_name("alert.json"),
        help="Path to alert JSON file.",
    )

    args = parser.parse_args()
    alert = load_alert(args.input)

    errors = validate_alert(alert)
    if errors:
        print("Alert validation failed:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)

    print_alert_summary(alert)

    diagnosis_scope = build_diagnosis_scope(alert)
    print("\n" + "=" * 80)
    print("Diagnosis Scope For Agent")
    print("=" * 80)
    print(json.dumps(diagnosis_scope, ensure_ascii=False, indent=2))

    print("\nValidation passed. This alert JSON can be used as Agent input.")


if __name__ == "__main__":
    main()
