"""Day78-Day84 daily executable artifact contracts."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def load_daily_module(day: str, filename: str):
    path = PROJECT_DIR / day / filename
    spec = importlib.util.spec_from_file_location(f"{day}_{path.stem}", path)
    assert spec and spec.loader, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_day78_inspects_real_package_structure() -> None:
    module = load_daily_module("day78_project_structure", "inspect_structure.py")
    result = module.inspect_structure(PROJECT_DIR)

    assert result["ready"] is True
    assert result["missing"] == []
    assert result["python_module_count"] >= 10
    assert result["layer_violations"] == []
    assert "observability" in result["boundaries"]


def test_day79_exposes_validated_config_snapshot() -> None:
    module = load_daily_module("day79_config_management", "show_config.py")
    result = module.build_config_snapshot(PROJECT_DIR)

    assert result["data_source_valid"] is True
    assert result["error_rate_threshold"] == 0.1
    assert result["max_top_errors"] == 5
    assert result["secret_fields_redacted"] is True


def test_day80_builds_reproducible_pytest_command() -> None:
    module = load_daily_module("day80_unit_tests", "run_unit_tests.py")
    command = module.build_test_command(PROJECT_DIR, sys.executable)

    assert command[:3] == [sys.executable, "-m", "pytest"]
    assert str(PROJECT_DIR / "tests") in command


def test_day81_smoke_exercises_health_and_analysis_api() -> None:
    module = load_daily_module("day81_api_wrapper", "smoke_api.py")
    result = module.run_api_smoke(PROJECT_DIR, "ALERT-071-002")

    assert result["health_status"] == 200
    assert result["analyze_status"] == 200
    assert result["root_cause"] == "service_b"
    assert result["ready_status"] == 200
    assert result["metrics_status"] == 200
    assert result["analysis_id"].startswith("anl-")


def test_day82_validates_container_contract_without_daemon() -> None:
    module = load_daily_module("day82_dockerization", "validate_container.py")
    result = module.validate_container_contract(PROJECT_DIR)

    assert result["valid"] is True
    assert result["missing_files"] == []
    assert result["checks"]["healthcheck"] is True
    assert result["checks"]["readiness_probe"] is True
    assert result["checks"]["report_volume"] is True


def test_day83_builds_e2e_subprocess_command() -> None:
    module = load_daily_module("day83_e2e_script", "run_day83_e2e.py")
    command = module.build_e2e_command(PROJECT_DIR, sys.executable, "ALERT-071-003")

    assert command[0] == sys.executable
    assert command[1].endswith("scripts\\run_e2e.py") or command[1].endswith("scripts/run_e2e.py")
    assert command[-1] == "ALERT-071-003"


def test_day84_engineering_audit_covers_delivery_surface() -> None:
    module = load_daily_module("day84_engineering_review", "engineering_audit.py")
    result = module.audit_delivery(PROJECT_DIR)

    assert result["ready"] is True
    assert result["missing"] == []
    assert result["test_file_count"] >= 6
    assert result["checks"]["versioned_api"] is True
    assert result["checks"]["structured_observability"] is True
