import subprocess
import sys
import json

import pytest


DAILY_MODULES = [
    "day71_rca_basics.demo_contract",
    "day72_rule_engine.demo_rules",
    "day73_dependency_propagation.demo_propagation",
    "day74_evidence_fusion.demo_evidence",
    "day75_rca_report.demo_report",
    "day76_end_to_end.run_scenarios",
    "day77_week_review.review_demo",
]

DAILY_SCRIPTS = [
    "day71_rca_basics/demo_contract.py",
    "day72_rule_engine/demo_rules.py",
    "day73_dependency_propagation/demo_propagation.py",
    "day74_evidence_fusion/demo_evidence.py",
    "day75_rca_report/demo_report.py",
    "day76_end_to_end/run_scenarios.py",
    "day77_week_review/review_demo.py",
]


@pytest.mark.parametrize("module_name", DAILY_MODULES)
def test_daily_demo_exposes_a_runnable_help_command(week_dir, module_name: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", module_name, "--help"],
        cwd=week_dir,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout.lower()


@pytest.mark.parametrize("script_path", DAILY_SCRIPTS)
def test_daily_demo_runs_as_documented_script_path(week_dir, script_path: str) -> None:
    result = subprocess.run(
        [sys.executable, str(week_dir / script_path), "--help"],
        cwd=week_dir,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout.lower()


def test_report_demo_writes_utf8_output(week_dir) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "day75_rca_report.demo_report", "--alert-id", "ALERT-071-001"],
        cwd=week_dir,
        capture_output=True,
        text=False,
        check=False,
    )

    assert result.returncode == 0, result.stderr.decode(errors="replace")
    output = result.stdout.decode("utf-8")
    assert "疑似发布回归" in output


def test_contract_demo_writes_machine_readable_audit(week_dir, tmp_path) -> None:
    output_path = tmp_path / "contract_audit.json"
    result = subprocess.run(
        [sys.executable, "-m", "day71_rca_basics.demo_contract", "--all", "--output", str(output_path)],
        cwd=week_dir,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    audit = json.loads(output_path.read_text(encoding="utf-8"))
    assert audit["valid_count"] == 3
    assert audit["invalid_count"] == 0


def test_end_to_end_demo_writes_reports_and_evaluation(week_dir, tmp_path) -> None:
    reports_dir = tmp_path / "reports"
    summary_path = tmp_path / "evaluation.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "day76_end_to_end.run_scenarios",
            "--reports-dir",
            str(reports_dir),
            "--summary",
            str(summary_path),
        ],
        cwd=week_dir,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["root_cause_accuracy"] == 1.0
    assert len(list(reports_dir.glob("*_rca_report.json"))) == 3


def test_week_review_enforces_quality_gate(week_dir, tmp_path) -> None:
    output_path = tmp_path / "week11_review.json"
    result = subprocess.run(
        [sys.executable, "-m", "day77_week_review.review_demo", "--output", str(output_path)],
        cwd=week_dir,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    review = json.loads(output_path.read_text(encoding="utf-8"))
    assert review["gate_status"] == "passed"
    assert review["checks"]["no_automatic_remediation"] is True
