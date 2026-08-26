import json
import shutil

from rca_core.pipeline import RCAWorkflow, run_pipeline


def test_three_demo_scenarios_produce_distinct_root_cause_reports(data_dir) -> None:
    reports = {
        alert_id: run_pipeline(alert_id, data_dir)
        for alert_id in ("ALERT-071-001", "ALERT-071-002", "ALERT-071-003")
    }

    assert reports["ALERT-071-001"]["root_cause_hypothesis"]["service"] == "service_b"
    assert reports["ALERT-071-002"]["root_cause_hypothesis"]["service"] == "mysql_inventory"
    assert reports["ALERT-071-003"]["root_cause_hypothesis"]["service"] == "external_payment_gateway"
    assert len({report["root_cause_hypothesis"]["summary"] for report in reports.values()}) == 3


def test_workflow_degrades_when_log_source_is_missing(data_dir, tmp_path) -> None:
    isolated = tmp_path / "data"
    isolated.mkdir()
    for source in data_dir.glob("*.json"):
        if source.name != "logs.json":
            shutil.copy2(source, isolated / source.name)
    alert = json.loads((isolated / "alerts.json").read_text(encoding="utf-8"))[0]

    result = RCAWorkflow(isolated).analyze(alert)

    assert result["generation"]["mode"] == "deterministic"
    assert result["evidence"]["source_status"]["logs"]["status"] == "unavailable"
    assert result["root_cause_hypothesis"]["service"]


class _FailingProvider:
    def complete(self, prompt: str):
        raise RuntimeError("provider unavailable")


def test_llm_mode_falls_back_to_deterministic_report(data_dir) -> None:
    alert = json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))[1]

    result = RCAWorkflow(data_dir, mode="llm", provider=_FailingProvider()).analyze(alert)

    assert result["generation"]["status"] == "fallback"
    assert result["generation"]["mode"] == "llm"
    assert result["root_cause_hypothesis"]["service"] == "mysql_inventory"
    assert "provider unavailable" not in json.dumps(result)
