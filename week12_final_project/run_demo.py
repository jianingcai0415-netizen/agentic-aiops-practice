"""Stable CLI entry point: analyze one local alert and save an RCA JSON report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from aiops_rca.agent import RCAService
from aiops_rca.config import load_settings
from aiops_rca.models import Alert


PROJECT_DIR = Path(__file__).resolve().parent


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Run a reproducible Agentic AIOps RCA demo.")
    parser.add_argument("--alert-id", default="ALERT-071-002", help="ID from data/alerts.json")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    alerts = json.loads((PROJECT_DIR / "data" / "alerts.json").read_text(encoding="utf-8"))
    raw_alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if raw_alert is None:
        raise SystemExit(f"Unknown alert id: {args.alert_id}")

    service = RCAService(load_settings())
    report = service.analyze(Alert.model_validate(raw_alert))
    output = service.save_report(report, args.output)
    print(json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2))
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
