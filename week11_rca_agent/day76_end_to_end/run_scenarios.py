"""Day 76: run all planned RCA scenarios and persist their reports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.evaluation import evaluate_reports
from rca_core.pipeline import DEFAULT_DATA_DIR, RCAWorkflow, run_scenarios, save_report


EXPECTED_ROOTS = {
    "ALERT-071-001": "service_b",
    "ALERT-071-002": "mysql_inventory",
    "ALERT-071-003": "external_payment_gateway",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Day76: run three end-to-end RCA scenarios")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--reports-dir", type=Path, default=Path(__file__).resolve().parents[1] / "reports")
    parser.add_argument("--summary", type=Path, default=Path(__file__).resolve().parent / "evaluation_summary.json")
    args = parser.parse_args()
    alerts = json.loads((args.data_dir / "alerts.json").read_text(encoding="utf-8"))
    reports = run_scenarios(alerts, RCAWorkflow(args.data_dir))
    for report in reports:
        save_report(report, args.reports_dir)
    evaluation = evaluate_reports(reports, EXPECTED_ROOTS)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2), encoding="utf-8")
    for report in reports:
        root = report["root_cause_hypothesis"]
        print(
            f"{report['alert']['alert_id']} | {report['alert']['alert_name']} | "
            f"root={root['service']} | confidence={root['confidence']}"
        )
    print(
        f"accuracy={evaluation['root_cause_accuracy']:.2%} "
        f"evidence_coverage={evaluation['evidence_citation_coverage']:.2%} "
        f"source_availability={evaluation['source_availability_rate']:.2%}"
    )
    print("reports saved under:", args.reports_dir)
    print("evaluation saved:", args.summary)
    if evaluation["root_cause_accuracy"] < 1.0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
