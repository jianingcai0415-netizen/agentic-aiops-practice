import json

from rca_core.evidence import collect_evidence
from rca_core.reporting import build_report
from rca_core.rules import apply_rules


def test_report_candidates_reference_real_evidence_items(data_dir) -> None:
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    alert = next(alert for alert in alerts if alert["alert_id"] == "ALERT-071-002")
    evidence = collect_evidence(alert, data_dir)

    report = build_report(evidence, apply_rules(evidence))

    known_ids = {item["id"] for item in report["evidence"]["items"]}
    assert report["severity"] == "critical"
    assert report["root_cause_hypothesis"]["service"] == "mysql_inventory"
    assert report["actions"]
    for candidate in report["suspected_root_causes"]:
        assert set(candidate["evidence_ids"]) <= known_ids
