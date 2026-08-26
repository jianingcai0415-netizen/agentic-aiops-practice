"""Load validated environment-driven settings and print a safe snapshot."""

from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from aiops_rca.config import Settings


def build_config_snapshot(project_dir: Path) -> dict[str, object]:
    settings = Settings.from_env(
        {
            "AIOPS_DATA_DIR": str(project_dir / "data"),
            "AIOPS_REPORT_DIR": str(project_dir / "reports"),
            "AIOPS_LLM_API_KEY": "diagnostic-only-secret",
        }
    )
    settings.validate_data_source()
    snapshot = settings.redacted_dict()
    return {
        "data_source_valid": True,
        **snapshot,
        "secret_fields_redacted": snapshot["llm_api_key"] == "***REDACTED***",
        "precedence": "explicit env mapping > built-in defaults",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(build_config_snapshot(PROJECT_DIR), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
