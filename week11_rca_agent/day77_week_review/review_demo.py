"""Day 77: summarize all Week 11 scenarios for a project review."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.evaluation import evaluate_reports
from rca_core.pipeline import DEFAULT_DATA_DIR, RCAWorkflow, run_scenarios
from day76_end_to_end.run_scenarios import EXPECTED_ROOTS


def main() -> None:
    parser = argparse.ArgumentParser(description="Day77: review Week11 RCA evidence chains")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "week11_review.json")
    parser.add_argument("--minimum-source-availability", type=float, default=0.95)
    args = parser.parse_args()
    alerts = json.loads((args.data_dir / "alerts.json").read_text(encoding="utf-8"))
    reports = run_scenarios(alerts, RCAWorkflow(args.data_dir))
    evaluation = evaluate_reports(reports, EXPECTED_ROOTS)
    print("alert_id | alerted_service | root_cause | confidence | evidence_items")
    for report in reports:
        root = report["root_cause_hypothesis"]
        print(
            f"{report['alert']['alert_id']} | {report['alert']['service']} | {root['service']} | "
            f"{root['confidence']} | {len(report['evidence']['items'])}"
        )
    unsafe_prefixes = ("kubectl ", "docker ", "restart ", "rollback ", "rm ")
    no_automatic_remediation = all(
        not action.strip().lower().startswith(unsafe_prefixes)
        for report in reports for action in report["actions"]
    )
    checks = {
        "three_distinct_root_causes": len({r["root_cause_hypothesis"]["service"] for r in reports}) == 3,
        "root_cause_accuracy_is_100_percent": evaluation["root_cause_accuracy"] == 1.0,
        "all_reports_cite_evidence": evaluation["evidence_citation_coverage"] == 1.0,
        "source_availability_meets_target": evaluation["source_availability_rate"] >= args.minimum_source_availability,
        "no_automatic_remediation": no_automatic_remediation,
    }
    review = {
        "gate_status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "evaluation": evaluation,
        "limitations": [
            "Ground truth comes from three controlled sandbox incidents, not production labels.",
            "Rule confidence is an auditable heuristic score and must not be interpreted as causal probability.",
            "Remediation remains advisory and requires human approval.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8")
    print("quality_gate:", review["gate_status"])
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'} {name}")
    print("review saved:", args.output)
    if review["gate_status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
