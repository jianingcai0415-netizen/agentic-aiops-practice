import json
import shutil

from rca_core.evidence import collect_evidence


def test_collect_evidence_returns_normalized_cross_source_items(data_dir) -> None:
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    latency_alert = next(alert for alert in alerts if alert["alert_id"] == "ALERT-071-002")

    evidence = collect_evidence(latency_alert, data_dir)

    assert evidence["alert"]["alert_id"] == "ALERT-071-002"
    assert evidence["topology"]["downstream_chain"] == ["service_b", "mysql_inventory"]
    assert {item["source"] for item in evidence["items"]} >= {
        "metric",
        "log",
        "topology",
    }
    assert len({item["id"] for item in evidence["items"]}) == len(evidence["items"])
    assert all({"id", "source", "service", "summary", "details"} <= item.keys() for item in evidence["items"])


def test_evidence_items_include_status_timestamp_and_source_audit(data_dir) -> None:
    alerts = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))
    evidence = collect_evidence(alerts[1], data_dir)

    assert evidence["source_status"]["metrics"]["status"] == "ok"
    assert evidence["source_status"]["logs"]["record_count"] >= 1
    assert all({"observed_at", "status"} <= item.keys() for item in evidence["items"])


def test_missing_history_source_degrades_without_stopping_rca(data_dir, tmp_path) -> None:
    isolated_data = tmp_path / "data"
    shutil.copytree(data_dir, isolated_data)
    (isolated_data / "history_cases.json").unlink()
    alerts = json.loads((isolated_data / "alerts.json").read_text(encoding="utf-8"))

    evidence = collect_evidence(alerts[1], isolated_data)

    assert evidence["source_status"]["history"]["status"] == "unavailable"
    assert "file not found" in evidence["source_status"]["history"]["error"]
    assert {item["source"] for item in evidence["items"]} >= {"metric", "log", "topology"}
