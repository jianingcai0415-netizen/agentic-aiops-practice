"""Versioned analysis lifecycle and backward-compatible synchronous endpoint."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status

from ...agent import RCAService
from ...models import AnalysisAccepted, AnalyzeRequest, RCAReport, ReportListResponse
from ...repositories import JsonReportRepository, ReportNotFoundError
from ..dependencies import get_rca_service, get_report_repository


router = APIRouter(tags=["rca"])


def _execute_analysis(app, service: RCAService, payload: AnalyzeRequest, analysis_id: str) -> None:
    app.state.analysis_status[analysis_id] = {"status": "running"}
    try:
        service.analyze(payload.alert, analysis_id=analysis_id)
    except Exception as exc:
        app.state.analysis_status[analysis_id] = {"status": "failed", "error_type": type(exc).__name__}
    else:
        app.state.analysis_status[analysis_id] = {"status": "completed"}


@router.post("/api/v1/analyses", response_model=AnalysisAccepted, status_code=status.HTTP_202_ACCEPTED)
def create_analysis(
    payload: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    service: RCAService = Depends(get_rca_service),
) -> AnalysisAccepted:
    analysis_id = f"anl-{uuid4().hex}"
    request.app.state.analysis_status[analysis_id] = {"status": "accepted"}
    background_tasks.add_task(_execute_analysis, request.app, service, payload, analysis_id)
    return AnalysisAccepted(analysis_id=analysis_id, status="accepted", report_url=f"/api/v1/analyses/{analysis_id}")


@router.get("/api/v1/analyses/{analysis_id}", response_model=RCAReport)
def get_analysis(
    analysis_id: str,
    repository: JsonReportRepository = Depends(get_report_repository),
) -> RCAReport:
    try:
        return repository.get(f"RCA-{analysis_id}")
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail="analysis not found") from exc


@router.get("/api/v1/reports", response_model=ReportListResponse)
def list_reports(
    limit: int = Query(default=50, ge=1, le=200),
    repository: JsonReportRepository = Depends(get_report_repository),
) -> ReportListResponse:
    reports = repository.list(limit=limit)
    return ReportListResponse(count=len(reports), items=reports)


@router.post("/analyze", response_model=RCAReport, deprecated=True)
def analyze_compatibility(payload: AnalyzeRequest, service: RCAService = Depends(get_rca_service)) -> RCAReport:
    return service.analyze(payload.alert)
