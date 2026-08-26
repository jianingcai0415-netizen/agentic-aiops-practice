"""Audit the final project surface expected in a GitHub-ready engineering demo."""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
REQUIRED = (
    "README.md",
    "run_demo.py",
    "aiops_rca/api/app.py",
    "aiops_rca/agent/service.py",
    "tests/test_api.py",
    "tests/test_e2e.py",
    "Dockerfile",
    "docker-compose.yml",
    "scripts/run_e2e.py",
)


def audit_delivery(project_dir: Path) -> dict[str, object]:
    missing = [path for path in REQUIRED if not (project_dir / path).is_file()]
    test_files = list((project_dir / "tests").glob("test_*.py"))
    readme_size = (project_dir / "README.md").stat().st_size if (project_dir / "README.md").is_file() else 0
    checks = {
        "required_files": not missing,
        "tests_present": len(test_files) >= 5,
        "readme_substantive": readme_size >= 1500,
        "sample_data_present": len(list((project_dir / "data").glob("*.json"))) >= 6,
        "versioned_api": "/api/v1/analyses" in (project_dir / "aiops_rca" / "api" / "routes" / "analysis.py").read_text(encoding="utf-8"),
        "structured_observability": all(
            (project_dir / path).is_file()
            for path in (
                "aiops_rca/observability/json_logging.py",
                "aiops_rca/observability/metrics.py",
                "aiops_rca/observability/middleware.py",
            )
        ),
        "atomic_repository": "os.fsync" in (project_dir / "aiops_rca" / "repositories" / "report_repository.py").read_text(encoding="utf-8"),
        "real_process_e2e": "subprocess.Popen" in (project_dir / "scripts" / "run_e2e.py").read_text(encoding="utf-8"),
    }
    return {
        "ready": all(checks.values()),
        "missing": missing,
        "checks": checks,
        "test_file_count": len(test_files),
        "readme_bytes": readme_size,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = audit_delivery(PROJECT_DIR)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ready"] else 1)


if __name__ == "__main__":
    main()
