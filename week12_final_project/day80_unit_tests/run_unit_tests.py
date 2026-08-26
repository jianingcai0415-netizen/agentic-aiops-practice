"""Run the Week12 regression suite through the active Python interpreter."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def build_test_command(project_dir: Path, python_executable: str) -> list[str]:
    return [python_executable, "-m", "pytest", str(project_dir / "tests"), "-q"]


def main() -> None:
    command = build_test_command(PROJECT_DIR, sys.executable)
    completed = subprocess.run(command, cwd=PROJECT_DIR, check=False)
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
