"""Expose Week14 support modules when tests run from the repository root."""

import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parent
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))
