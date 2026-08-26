"""Run the Week12 RCA CLI with stable local evidence for the Day89 demo."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.demo import build_demo_plan, run_week12_demo


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the reproducible <=3 minute RCA demo.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--alert-id", default="ALERT-071-002")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("demo_output_report.json"))
    args = parser.parse_args()

    alerts_path = args.repo_root / "week12_final_project" / "data" / "alerts.json"
    alerts = json.loads(alerts_path.read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if alert is None:
        raise SystemExit(f"Unknown alert id: {args.alert_id}")
    sample_path = Path(__file__).resolve().parents[1] / "demo" / "sample_alert.json"
    write_json(sample_path, alert)

    execution = run_week12_demo(args.repo_root, args.alert_id, args.output)
    if execution["returncode"] == 0 and args.output.is_file():
        stable_report = Path(__file__).resolve().parents[1] / "demo" / "sample_report.json"
        stable_report.write_text(args.output.read_text(encoding="utf-8"), encoding="utf-8")
    execution["demo_plan"] = build_demo_plan()
    execution_path = Path(__file__).with_name("demo_execution.json")
    write_json(execution_path, execution)
    if execution["returncode"] != 0 or not execution["report_verification"]["passed"]:
        raise SystemExit(f"Demo failed. See: {execution_path}")
    print(f"Demo completed for {args.alert_id}; report: {args.output}")
    print(f"Execution record: {execution_path}")


if __name__ == "__main__":
    main()
