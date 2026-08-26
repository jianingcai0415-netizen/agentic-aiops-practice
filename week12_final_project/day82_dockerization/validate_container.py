"""Validate the static Docker delivery contract without requiring Docker Desktop."""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def validate_container_contract(project_dir: Path) -> dict[str, object]:
    required = ["Dockerfile", "docker-compose.yml", ".dockerignore", "requirements.txt"]
    missing = [name for name in required if not (project_dir / name).is_file()]
    dockerfile = (project_dir / "Dockerfile").read_text(encoding="utf-8") if not missing else ""
    compose = (project_dir / "docker-compose.yml").read_text(encoding="utf-8") if not missing else ""
    checks = {
        "non_buffered_python": "PYTHONUNBUFFERED=1" in dockerfile,
        "uvicorn_command": "aiops_rca.api:app" in dockerfile,
        "healthcheck": "healthcheck:" in compose.lower() and "HEALTHCHECK" in dockerfile,
        "readiness_probe": "/ready" in dockerfile and "/ready" in compose,
        "report_volume": "/app/reports" in compose and "volumes:" in compose,
        "data_dir_configured": "AIOPS_DATA_DIR" in compose,
        "non_root_user": "USER appuser" in dockerfile,
    }
    return {"valid": not missing and all(checks.values()), "missing_files": missing, "checks": checks}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = validate_container_contract(PROJECT_DIR)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
