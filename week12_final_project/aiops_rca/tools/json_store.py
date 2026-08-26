"""Small local JSON adapter used as a replaceable evidence-source boundary."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class EvidenceDataError(RuntimeError):
    """Raised when local demo evidence is unreadable or malformed."""


class JsonEvidenceStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def read(self, filename: str) -> Any:
        path = self.data_dir / filename
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise EvidenceDataError(f"evidence file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise EvidenceDataError(f"invalid JSON in evidence file: {path}") from exc
