"""Pydantic contracts shared by the CLI, service layer, and FastAPI layer."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class Alert(BaseModel):
    alert_id: str = Field(min_length=1, examples=["ALERT-071-002"])
    alert_name: str = Field(min_length=1)
    service: str = Field(min_length=1)
    severity: Literal["info", "warning", "critical"] = "warning"
    starts_at: datetime
    metric: str = Field(min_length=1)
    current_value: float
    threshold: float
    description: str = ""

    @field_validator("threshold")
    @classmethod
    def threshold_must_be_positive(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("threshold must be greater than zero")
        return value


class AnalyzeRequest(BaseModel):
    alert: Alert


class RootCauseHypothesis(BaseModel):
    service: str
    confidence: float = Field(ge=0, le=0.99)
    summary: str


class CandidateCause(BaseModel):
    service: str
    confidence: float = Field(ge=0, le=0.99)
    reasons: list[str]
    evidence: list[dict[str, Any]]


class RCAReport(BaseModel):
    analysis_id: str = Field(min_length=1)
    report_id: str
    alert: Alert
    generated_at: datetime
    severity: Literal["info", "warning", "critical"]
    root_cause_hypothesis: RootCauseHypothesis
    suspected_root_causes: list[CandidateCause]
    evidence: dict[str, Any]
    actions: list[str]
    limitations: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["aiops_rca_api"]


class ReadinessResponse(BaseModel):
    status: Literal["ready"]
    service: Literal["aiops_rca_api"]
    data_dir: str


class AnalysisAccepted(BaseModel):
    analysis_id: str
    status: Literal["accepted"]
    report_url: str


class ReportListResponse(BaseModel):
    count: int
    items: list[RCAReport]
