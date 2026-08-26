from __future__ import annotations

import json
import subprocess
import sys
from time import perf_counter
from pathlib import Path
from typing import Any


def build_demo_plan() -> dict[str, Any]:
    steps = [
        {"name": "输入告警", "seconds": 20, "purpose": "展示 alert_id、服务、指标与阈值。"},
        {"name": "运行 RCA", "seconds": 45, "purpose": "调用 Week12 本地 RCA CLI，不依赖外部基础设施。"},
        {"name": "解读证据链", "seconds": 70, "purpose": "解释拓扑、指标、发布、日志与历史案例如何收敛。"},
        {"name": "边界与问答", "seconds": 35, "purpose": "说明 Human-in-the-loop 与生产替换路径。"},
    ]
    return {"maximum_seconds": 180, "steps": steps, "total_seconds": sum(step["seconds"] for step in steps)}


def verify_demo_report(report_path: Path) -> dict[str, Any]:
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return {"passed": False, "missing_fields": [str(error)]}
    required = ["root_cause_hypothesis", "evidence", "actions"]
    missing = [field for field in required if field not in report]
    if not report.get("alert_id") and not report.get("report_id"):
        missing.append("alert_id or report_id")
    if "root_cause_hypothesis" in report and not report["root_cause_hypothesis"].get("service"):
        missing.append("root_cause_hypothesis.service")
    return {
        "passed": not missing,
        "missing_fields": missing,
        "alert_id": report.get("alert_id") or report.get("report_id"),
    }


def run_week12_demo(repo_root: Path, alert_id: str, output_path: Path) -> dict[str, Any]:
    """Run the stable local Week12 demo and return sanitized execution facts."""
    project_dir = repo_root / "week12_final_project"
    command = [
        sys.executable,
        str(project_dir / "run_demo.py"),
        "--alert-id",
        alert_id,
        "--output",
        str(output_path),
    ]
    execution = run_demo_pipeline(command, cwd=project_dir, timeout_seconds=30.0)
    completed_returncode = execution["returncode"]
    verification = verify_demo_report(output_path) if completed_returncode == 0 else {"passed": False, "missing_fields": ["demo command failed"]}
    return {
        "command": command,
        "returncode": completed_returncode,
        "status": execution["status"],
        "duration_seconds": execution["duration_seconds"],
        "stdout_tail": execution["stdout"].splitlines()[-3:] if execution["stdout"] else [],
        "stderr": execution["stderr"].strip(),
        "report_path": str(output_path),
        "report_verification": verification,
    }


def run_demo_pipeline(command: list[str], *, cwd: Path, timeout_seconds: float = 30.0) -> dict[str, Any]:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    started = perf_counter()
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
            encoding="utf-8",
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "timeout",
            "returncode": None,
            "duration_seconds": round(perf_counter() - started, 3),
            "stdout": (exc.stdout or "") if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "") if isinstance(exc.stderr, str) else "",
        }
    return {
        "status": "completed" if completed.returncode == 0 else "failed",
        "returncode": completed.returncode,
        "duration_seconds": round(perf_counter() - started, 3),
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }
