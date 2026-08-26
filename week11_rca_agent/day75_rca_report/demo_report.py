"""Day 75: generate one traceable RCA report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.llm_provider import OpenAICompatibleProvider, ProviderConfig
from rca_core.pipeline import DEFAULT_DATA_DIR, RCAWorkflow, save_report


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day75: generate a traceable RCA report")
    parser.add_argument("--alert-id", default="ALERT-071-002")
    parser.add_argument("--mode", choices=("deterministic", "llm"), default="deterministic")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--output", type=Path, help="Write report to an explicit file")
    parser.add_argument("--save", action="store_true", help="Write the report into week11_rca_agent/reports")
    args = parser.parse_args()
    alerts = json.loads((args.data_dir / "alerts.json").read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if alert is None:
        parser.error(f"unknown alert_id: {args.alert_id}")
    provider = OpenAICompatibleProvider(ProviderConfig.from_env()) if args.mode == "llm" else None
    report = RCAWorkflow(args.data_dir, mode=args.mode, provider=provider).analyze(alert)
    print(json.dumps(report["root_cause_hypothesis"], ensure_ascii=False, indent=2))
    if report.get("llm_assessment"):
        print("llm_assessment:", json.dumps(report["llm_assessment"], ensure_ascii=False, indent=2))
    print("generation:", json.dumps(report["generation"], ensure_ascii=False))
    print("action_count:", len(report["actions"]))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("saved:", args.output)
    if args.save:
        print("saved:", save_report(report))


if __name__ == "__main__":
    main()
