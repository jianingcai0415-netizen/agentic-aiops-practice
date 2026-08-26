from pathlib import Path

import sys

from packaging_tools.demo import build_demo_plan, run_demo_pipeline, verify_demo_report


def test_demo_plan_is_bounded_to_three_minutes() -> None:
    plan = build_demo_plan()

    assert sum(step["seconds"] for step in plan["steps"]) <= 180
    assert [step["name"] for step in plan["steps"]][:2] == ["输入告警", "运行 RCA"]


def test_demo_report_verifier_requires_traceable_rca_fields(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    report.write_text('{"alert_id":"A-1","root_cause_hypothesis":{"service":"service_b"},"evidence":{},"actions":[]}', encoding="utf-8")

    assert verify_demo_report(report)["passed"] is True


def test_demo_runner_terminates_command_after_timeout(tmp_path: Path) -> None:
    script = tmp_path / "slow.py"
    script.write_text("import time; time.sleep(2)", encoding="utf-8")

    result = run_demo_pipeline([sys.executable, str(script)], cwd=tmp_path, timeout_seconds=0.1)

    assert result["status"] == "timeout"
    assert result["returncode"] is None
    assert result["duration_seconds"] < 1.5
