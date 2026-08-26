import json
from pathlib import Path

from fastapi.testclient import TestClient

from aiops_rca.api import create_app


PROJECT_DIR = Path(__file__).resolve().parents[1]


def load_alert_payload(alert_id: str) -> dict:
    alerts = json.loads((PROJECT_DIR / "data" / "alerts.json").read_text(encoding="utf-8"))
    return {"alert": next(item for item in alerts if item["alert_id"] == alert_id)}


def test_health_endpoint_exposes_ready_status(settings):
    client = TestClient(create_app(settings))
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "aiops_rca_api"}
    assert response.headers["x-request-id"]
    assert client.get("/ready").json()["status"] == "ready"


def test_analyze_endpoint_returns_valid_traceable_rca_report(settings):
    response = TestClient(create_app(settings)).post("/analyze", json=load_alert_payload("ALERT-071-002"))

    assert response.status_code == 200
    body = response.json()
    assert body["root_cause_hypothesis"]["service"] == "service_b"
    assert body["evidence"]["logs"]["service_b"]["top_errors"]


def test_analyze_endpoint_rejects_incomplete_alert(settings):
    response = TestClient(create_app(settings)).post("/analyze", json={"alert": {"service": "service_a"}})

    assert response.status_code == 422


def test_versioned_analysis_lifecycle_and_report_listing(settings):
    client = TestClient(create_app(settings))

    created = client.post(
        "/api/v1/analyses",
        json=load_alert_payload("ALERT-071-002"),
        headers={"X-Request-ID": "req-api-test"},
    )

    assert created.status_code == 202
    assert created.headers["x-request-id"] == "req-api-test"
    analysis_id = created.json()["analysis_id"]
    fetched = client.get(f"/api/v1/analyses/{analysis_id}")
    listed = client.get("/api/v1/reports?limit=10")
    assert fetched.status_code == 200
    assert fetched.json()["analysis_id"] == analysis_id
    assert fetched.json()["root_cause_hypothesis"]["service"] == "service_b"
    assert any(item["analysis_id"] == analysis_id for item in listed.json()["items"])


def test_unknown_analysis_returns_404(settings):
    response = TestClient(create_app(settings)).get("/api/v1/analyses/anl-missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "analysis not found"


def test_metrics_endpoint_exposes_http_and_analysis_metrics(settings):
    client = TestClient(create_app(settings))
    client.post("/api/v1/analyses", json=load_alert_payload("ALERT-071-001"))

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "aiops_rca_http_requests_total" in response.text
    assert "aiops_rca_analyses_total" in response.text
