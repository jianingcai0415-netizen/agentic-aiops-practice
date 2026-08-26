"""Persistence boundaries for generated RCA artifacts."""

from .report_repository import JsonReportRepository, ReportNotFoundError

__all__ = ["JsonReportRepository", "ReportNotFoundError"]
