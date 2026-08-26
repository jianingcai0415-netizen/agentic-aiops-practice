"""Typed FastAPI dependency accessors."""

from __future__ import annotations

from fastapi import Request

from ..agent import RCAService
from ..repositories import JsonReportRepository


def get_rca_service(request: Request) -> RCAService:
    return request.app.state.rca_service


def get_report_repository(request: Request) -> JsonReportRepository:
    return request.app.state.rca_service.repository
