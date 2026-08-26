"""Real-process API acceptance test for the Week12 RCA service."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PROJECT_DIR = Path(__file__).resolve().parents[1]


def _unlink_with_retry(path: Path, attempts: int = 20, delay: float = 0.05) -> None:
    """Remove a completed subprocess log despite short-lived Windows locks."""
    for attempt in range(attempts):
        try:
            path.unlink(missing_ok=True)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _request_json(url: str, *, payload: dict[str, Any] | None = None, timeout: float = 2.0) -> tuple[int, Any]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST" if payload is not None else "GET",
        headers={"Content-Type": "application/json", "X-Request-ID": "req-week12-e2e"},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else None
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = raw
        return exc.code, parsed


def _wait_until_ready(base_url: str, process: subprocess.Popen, deadline: float) -> None:
    last_error = "server did not respond"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Uvicorn exited before readiness with code {process.returncode}")
        try:
            status, _ = _request_json(f"{base_url}/ready")
            if status == 200:
                return
            last_error = f"readiness returned HTTP {status}"
        except (URLError, TimeoutError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(0.1)
    raise TimeoutError(f"Uvicorn readiness timed out: {last_error}")


def _wait_for_report(base_url: str, analysis_id: str, deadline: float) -> dict[str, Any]:
    while time.monotonic() < deadline:
        status, body = _request_json(f"{base_url}/api/v1/analyses/{analysis_id}")
        if status == 200:
            return body
        if status != 404:
            raise RuntimeError(f"report polling returned HTTP {status}: {body}")
        time.sleep(0.1)
    raise TimeoutError(f"analysis {analysis_id} did not produce a report before timeout")


def run_real_e2e(alert: dict[str, Any], output: Path, *, port: int = 0, timeout: float = 15.0) -> dict[str, Any]:
    active_port = port or _free_port()
    base_url = f"http://127.0.0.1:{active_port}"
    output.parent.mkdir(parents=True, exist_ok=True)
    server_log = output.with_suffix(".server.log")
    environment = os.environ.copy()
    environment.update(
        {
            "AIOPS_DATA_DIR": str(PROJECT_DIR / "data"),
            "AIOPS_REPORT_DIR": str(output.parent / "service_reports"),
            "AIOPS_API_HOST": "127.0.0.1",
            "AIOPS_API_PORT": str(active_port),
        }
    )
    command = [
        sys.executable, "-m", "uvicorn", "aiops_rca.api:app",
        "--host", "127.0.0.1", "--port", str(active_port), "--log-level", "warning",
    ]
    deadline = time.monotonic() + timeout
    completed_report: dict[str, Any] | None = None
    with server_log.open("w", encoding="utf-8") as log_handle:
        process = subprocess.Popen(
            command,
            cwd=PROJECT_DIR,
            env=environment,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            _wait_until_ready(base_url, process, deadline)
            print("GET /ready returned 200")
            status, accepted = _request_json(f"{base_url}/api/v1/analyses", payload={"alert": alert})
            if status != 202:
                raise RuntimeError(f"analysis submission returned HTTP {status}: {accepted}")
            print("POST /api/v1/analyses returned 202")
            report = _wait_for_report(base_url, accepted["analysis_id"], deadline)
            print("GET /api/v1/analyses/{analysis_id} returned 200")
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            completed_report = report
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    if completed_report is None:
        raise RuntimeError("E2E process ended without a report")
    _unlink_with_retry(server_log)
    return completed_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Start Uvicorn and verify the complete RCA API lifecycle.")
    parser.add_argument("--alert-id", default="ALERT-071-002")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "reports" / "api_e2e_report.json")
    parser.add_argument("--port", type=int, default=0, help="Use 0 to select an available local port")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    alerts = json.loads((PROJECT_DIR / "data" / "alerts.json").read_text(encoding="utf-8"))
    alert = next((item for item in alerts if item["alert_id"] == args.alert_id), None)
    if alert is None:
        raise SystemExit(f"Unknown alert id: {args.alert_id}")
    run_real_e2e(alert, args.output, port=args.port, timeout=args.timeout)
    print(f"Saved API e2e report: {args.output}")


if __name__ == "__main__":
    main()
