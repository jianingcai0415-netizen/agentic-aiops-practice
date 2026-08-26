"""Launch the canonical API end-to-end check as a child process."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def build_e2e_command(project_dir: Path, python_executable: str, alert_id: str) -> list[str]:
    return [python_executable, str(project_dir / "scripts" / "run_e2e.py"), "--alert-id", alert_id]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Week12 API end-to-end acceptance check")
    parser.add_argument("--alert-id", default="ALERT-071-002")
    args = parser.parse_args()
    completed = subprocess.run(
        build_e2e_command(PROJECT_DIR, sys.executable, args.alert_id),
        cwd=PROJECT_DIR,
        check=False,
    )
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
