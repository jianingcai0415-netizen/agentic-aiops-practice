"""Make the Week11 package importable from both week and repository roots."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))


@pytest.fixture
def week_dir() -> Path:
    return WEEK_DIR


@pytest.fixture
def data_dir() -> Path:
    return WEEK_DIR / "data"
