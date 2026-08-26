from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def repository_root() -> Path:
    """Return the repository root when called from the Week 13 package."""
    return Path(__file__).resolve().parents[2]


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def relative_path(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()
