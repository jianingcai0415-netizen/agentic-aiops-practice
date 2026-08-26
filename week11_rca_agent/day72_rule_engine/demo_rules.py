"""Day 72: inspect deterministic RCA rule candidates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.evidence import collect_evidence
from rca_core.rule_config import load_rule_definitions
from rca_core.rules import evaluate_rules


def main() -> None:
    parser = argparse.ArgumentParser(description="Day72: run explainable RCA rules")
    parser.add_argument("--alert-id", default="ALERT-071-001")
    parser.add_argument("--rules", type=Path, help="Declarative rule JSON")
    parser.add_argument("--output", type=Path, help="Write ranked candidates and score traces")
    args = parser.parse_args()
    week_dir = Path(__file__).resolve().parents[1]
    data_dir = week_dir / "data"
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if alert is None:
        parser.error(f"unknown alert_id: {args.alert_id}")
    rules_path = args.rules or data_dir / "rules.json"
    rules = load_rule_definitions(rules_path)
    candidates = evaluate_rules(collect_evidence(alert, data_dir), rules)
    artifact = {
        "alert_id": alert["alert_id"],
        "rules_path": str(rules_path),
        "rule_count": len(rules),
        "candidate_count": len(candidates),
        "candidates": candidates,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    for position, candidate in enumerate(candidates, start=1):
        print(
            f"{position}. service={candidate['service']} raw_score={candidate['raw_score']} "
            f"confidence={candidate['confidence']} rules={','.join(candidate['rule_hits'])}"
        )
        for trace in candidate["score_trace"]:
            print(f"   {trace['contribution']:+.2f} {trace['rule_id']} <- {trace['evidence_id']}")


if __name__ == "__main__":
    main()
