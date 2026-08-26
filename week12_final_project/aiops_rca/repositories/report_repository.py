"""Atomic filesystem repository for RCA reports."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from uuid import uuid4

from pydantic import ValidationError

from ..models import RCAReport


class ReportNotFoundError(LookupError):
    pass


class ReportRepositoryError(RuntimeError):
    pass


class JsonReportRepository:
    def __init__(self, report_dir: Path) -> None:
        self.report_dir = report_dir.expanduser().resolve()
        self.report_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _filename(report_id: str) -> str:
        if not isinstance(report_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", report_id):
            raise ValueError("report_id contains unsafe characters")
        return f"{report_id}.json"

    def save(self, report: RCAReport) -> Path:
        target = self.report_dir / self._filename(report.report_id)
        temporary = self.report_dir / f".{target.name}.{uuid4().hex}.tmp"
        payload = json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2)
        try:
            with temporary.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            temporary.replace(target)
        except OSError as exc:
            temporary.unlink(missing_ok=True)
            raise ReportRepositoryError(f"cannot save report {report.report_id}") from exc
        return target

    def get(self, report_id: str) -> RCAReport:
        path = self.report_dir / self._filename(report_id)
        try:
            return RCAReport.model_validate_json(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ReportNotFoundError(report_id) from exc
        except (OSError, ValidationError, json.JSONDecodeError) as exc:
            raise ReportRepositoryError(f"cannot load report {report_id}") from exc

    def list(self, *, limit: int = 100) -> list[RCAReport]:
        if limit <= 0 or limit > 1000:
            raise ValueError("limit must be within 1..1000")
        paths = sorted(self.report_dir.glob("RCA-*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
        return [self.get(path.stem) for path in paths[:limit]]
