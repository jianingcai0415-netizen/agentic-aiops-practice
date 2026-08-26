"""Day 74: collect and inspect normalized multi-source evidence."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.evidence import collect_evidence


def main() -> None:
    parser = argparse.ArgumentParser(description="Day74: collect normalized RCA evidence")
    parser.add_argument("--alert-id", default="ALERT-071-002")
    parser.add_argument("--output", type=Path, help="Write the complete normalized evidence bundle")
    args = parser.parse_args()
    week_dir = Path(__file__).resolve().parents[1]
    data_dir = week_dir / "data"
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if alert is None:
        parser.error(f"unknown alert_id: {args.alert_id}")
    evidence = collect_evidence(alert, data_dir)
    counts = Counter(item["source"] for item in evidence["items"])
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print("alert_id:", evidence["alert"]["alert_id"])
    print("observed_services:", ", ".join(evidence["observed_services"]))
    print("evidence_counts:", dict(sorted(counts.items())))
    for source, status in evidence["source_status"].items():
        print(f"source={source} status={status['status']} records={status['record_count']} duration_ms={status['duration_ms']}")
    print("query_windows:", json.dumps(evidence["windows"], ensure_ascii=False))
    print("first_evidence_item:", json.dumps(evidence["items"][0], ensure_ascii=False))


if __name__ == "__main__":
    main()
