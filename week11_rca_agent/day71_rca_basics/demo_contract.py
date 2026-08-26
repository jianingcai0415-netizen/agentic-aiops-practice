"""Day 71: validate the minimum RCA alert contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.schema import REQUIRED_ALERT_FIELDS, validate_alert


def audit_alerts(alerts: list[dict], alert_id: str | None = None) -> dict:
    selected = alerts if alert_id is None else [item for item in alerts if item.get("alert_id") == alert_id]
    if not selected:
        raise ValueError(f"unknown alert_id: {alert_id}")
    valid: list[dict] = []
    invalid: list[dict] = []
    for position, alert in enumerate(selected, start=1):
        try:
            normalized = validate_alert(alert)
        except ValueError as exc:
            invalid.append({"position": position, "alert_id": alert.get("alert_id"), "error": str(exc)})
        else:
            valid.append(
                {
                    "alert_id": normalized["alert_id"],
                    "service": normalized["service"],
                    "severity": normalized["severity"],
                    "starts_at": normalized["starts_at"],
                    "threshold_ratio": round(normalized["current_value"] / normalized["threshold"], 4)
                    if normalized["threshold"] != 0 else None,
                }
            )
    return {
        "contract": "RCAAlert/v1",
        "required_fields": sorted(REQUIRED_ALERT_FIELDS),
        "valid_count": len(valid),
        "invalid_count": len(invalid),
        "valid_alerts": valid,
        "invalid_alerts": invalid,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Day71: validate an RCA alert contract")
    parser.add_argument("--alert-id", default="ALERT-071-001")
    parser.add_argument("--all", action="store_true", help="Validate every alert in the fixture")
    parser.add_argument("--input", type=Path, help="Override the default alerts.json path")
    parser.add_argument("--output", type=Path, help="Write the contract audit as UTF-8 JSON")
    args = parser.parse_args()
    week_dir = Path(__file__).resolve().parents[1]
    input_path = args.input or week_dir / "data" / "alerts.json"
    alerts = json.loads(input_path.read_text(encoding="utf-8"))
    audit = audit_alerts(alerts, None if args.all else args.alert_id)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    if audit["invalid_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
