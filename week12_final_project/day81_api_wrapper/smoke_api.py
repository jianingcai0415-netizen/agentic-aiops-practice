"""Exercise the FastAPI health and RCA endpoints without a network server."""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

warnings.filterwarnings("ignore", message="Using `httpx` with `starlette.testclient` is deprecated")

from fastapi.testclient import TestClient

from aiops_rca.api import create_app
from aiops_rca.config import Settings


def run_api_smoke(project_dir: Path, alert_id: str) -> dict[str, object]:
    alerts = json.loads((project_dir / "data" / "alerts.json").read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == alert_id), None)
    if alert is None:
        return {"health_status": 0, "analyze_status": 0, "error": f"unknown alert: {alert_id}"}

    settings = Settings(data_dir=project_dir / "data", report_dir=project_dir / "reports")
    client = TestClient(create_app(settings))
    health = client.get("/health")
    ready = client.get("/ready")
    accepted = client.post("/api/v1/analyses", json={"alert": alert})
    accepted_body = accepted.json() if accepted.status_code == 202 else {}
    analysis = client.get(f"/api/v1/analyses/{accepted_body.get('analysis_id', 'missing')}")
    metrics = client.get("/metrics")
    body = analysis.json() if analysis.status_code == 200 else {}
    return {
        "health_status": health.status_code,
        "ready_status": ready.status_code,
        "submission_status": accepted.status_code,
        "analyze_status": analysis.status_code,
        "metrics_status": metrics.status_code,
        "request_id": accepted.headers.get("x-request-id"),
        "analysis_id": accepted_body.get("analysis_id"),
        "report_id": body.get("report_id"),
        "root_cause": body.get("root_cause_hypothesis", {}).get("service"),
        "metrics_contains_analysis_counter": "aiops_rca_analyses_total" in metrics.text,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = run_api_smoke(PROJECT_DIR, "ALERT-071-002")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    ok = (
        result["health_status"] == result["ready_status"] == result["analyze_status"] == result["metrics_status"] == 200
        and result["submission_status"] == 202
    )
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
