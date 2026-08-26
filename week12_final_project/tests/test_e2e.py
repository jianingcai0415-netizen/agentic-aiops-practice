import json
import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def test_cross_platform_e2e_script_calls_api_and_writes_report(tmp_path):
    report_path = tmp_path / "api_e2e_report.json"
    command = [
        sys.executable,
        str(PROJECT_DIR / "scripts" / "run_e2e.py"),
        "--alert-id",
        "ALERT-071-002",
        "--output",
        str(report_path),
    ]

    completed = subprocess.run(command, cwd=PROJECT_DIR, capture_output=True, text=True, check=False)

    assert completed.returncode == 0, completed.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["root_cause_hypothesis"]["service"] == "service_b"
    assert report["analysis_id"].startswith("anl-")
    assert "GET /ready returned 200" in completed.stdout
    assert "POST /api/v1/analyses returned 202" in completed.stdout
    assert "GET /api/v1/analyses/{analysis_id} returned 200" in completed.stdout
    assert not report_path.with_suffix(".server.log").exists()
