import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from aiops_rca.config import Settings


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=PROJECT_DIR / "data",
        report_dir=tmp_path / "reports",
        metrics_window_minutes=10,
        logs_window_minutes=10,
        deployment_lookback_hours=24,
        latency_threshold_seconds=1.0,
        error_rate_threshold=0.1,
        max_top_errors=5,
    )
