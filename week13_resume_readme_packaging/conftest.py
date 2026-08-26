"""Allow Week13 tests to run from either the week folder or repository root."""

from __future__ import annotations

import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parent
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))
