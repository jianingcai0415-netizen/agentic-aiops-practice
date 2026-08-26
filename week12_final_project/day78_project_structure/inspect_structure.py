"""Inspect the Week12 package boundaries and report missing delivery files."""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
REQUIRED_PATHS = (
    "aiops_rca/config.py",
    "aiops_rca/models.py",
    "aiops_rca/agent/service.py",
    "aiops_rca/api/app.py",
    "aiops_rca/tools/metrics.py",
    "aiops_rca/tools/logs.py",
    "aiops_rca/tools/deployments.py",
    "aiops_rca/tools/topology.py",
    "aiops_rca/tools/history.py",
    "aiops_rca/tools/base.py",
    "aiops_rca/repositories/report_repository.py",
    "aiops_rca/observability/json_logging.py",
    "aiops_rca/observability/metrics.py",
    "aiops_rca/api/routes/analysis.py",
    "run_demo.py",
)


def inspect_structure(project_dir: Path) -> dict[str, object]:
    missing = [path for path in REQUIRED_PATHS if not (project_dir / path).is_file()]
    modules = list((project_dir / "aiops_rca").rglob("*.py"))
    layer_violations: list[str] = []
    forbidden = {
        "tools": ("aiops_rca.api", "aiops_rca.agent"),
        "repositories": ("aiops_rca.api",),
        "observability": ("aiops_rca.agent",),
    }
    for layer, imports in forbidden.items():
        for module_path in (project_dir / "aiops_rca" / layer).rglob("*.py"):
            source = module_path.read_text(encoding="utf-8")
            for forbidden_import in imports:
                if forbidden_import in source:
                    layer_violations.append(f"{module_path.relative_to(project_dir)} imports {forbidden_import}")
    boundaries = [
        name for name in ("api", "agent", "tools", "repositories", "observability", "config", "models")
        if (project_dir / "aiops_rca" / name).exists() or (project_dir / "aiops_rca" / f"{name}.py").exists()
    ]
    return {
        "ready": not missing and not layer_violations,
        "missing": missing,
        "python_module_count": len(modules),
        "boundaries": boundaries,
        "layer_violations": layer_violations,
        "architecture_rule": "API may depend inward; tools and repositories must not import API or agent orchestration.",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = inspect_structure(PROJECT_DIR)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["ready"] else 1)


if __name__ == "__main__":
    main()
