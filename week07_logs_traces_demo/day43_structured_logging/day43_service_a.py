import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import requests
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

SERVICE_NAME = "service_a"
INVENTORY_URL = "http://127.0.0.1:8001/api/inventory"

LOG_DIR = Path(__file__).parent / "logs"
# __file__ 是 Python 内置的魔法变量，代表当前脚本文件在磁盘上的路径,Path(__file__) 将其转换成 pathlib.Path 对象
LOG_DIR.mkdir(exist_ok=True)
# mkdir() 方法用于创建目录，exist_ok=True 表示如果目录已存在则不报错
# 默认为 False。如果设为 False，当 logs 文件夹已经存在时，mkdir() 会直接抛出 FileExistsError 异常，程序崩溃

logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    formatter = logging.Formatter("%(message)s")

    file_handler = logging.FileHandler(LOG_DIR / "service_a.jsonl", encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_log(
    level: str,
    event: str,
    request_id: str,
    trace_id: str,
    method: str,
    endpoint: str,
    status_code: int | None,
    duration_ms: float | None,
    **extra,
) -> None:
    record = {
        "timestamp": now_iso(),
        "level": level,
        "service": SERVICE_NAME,
        "event": event,
        "request_id": request_id,
        "trace_id": trace_id,
        "method": method,
        "endpoint": endpoint,
        "status_code": status_code,
        "duration_ms": duration_ms,
    }
    record.update(extra)
    logger.log(getattr(logging, level), json.dumps(record, ensure_ascii=False))


app = FastAPI(title="Day43 Service A - Order")


@app.middleware("http")
async def structured_log_middleware(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or str(uuid4())
    request_id = str(uuid4())
    request.state.trace_id = trace_id
    request.state.request_id = request_id

    start_time = time.time()

    write_log(
        level="INFO",
        event="request_started",
        request_id=request_id,
        trace_id=trace_id,
        method=request.method,
        endpoint=request.url.path,
        status_code=None,
        duration_ms=None,
    )

    try:
        response = await call_next(request)
        duration_ms = round((time.time() - start_time) * 1000, 3)

        write_log(
            level="INFO" if response.status_code < 500 else "ERROR",
            event="request_completed",
            request_id=request_id,
            trace_id=trace_id,
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        response.headers["X-Trace-Id"] = trace_id
        response.headers["X-Request-Id"] = request_id
        return response

    except Exception as exc:
        duration_ms = round((time.time() - start_time) * 1000, 3)

        write_log(
            level="ERROR",
            event="request_failed",
            request_id=request_id,
            trace_id=trace_id,
            method=request.method,
            endpoint=request.url.path,
            status_code=500,
            duration_ms=duration_ms,
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise


def call_inventory_service(
    item_id: int,
    trace_id: str,
    request_id: str,
    simulate_b_slow: bool,
    simulate_b_error: bool,
) -> dict:
    params = {
        "item_id": item_id,
        "simulate_slow": simulate_b_slow,
        "simulate_error": simulate_b_error,
    }

    start_time = time.time()

    write_log(
        level="INFO",
        event="downstream_call_started",
        request_id=request_id,
        trace_id=trace_id,
        method="GET",
        endpoint="/api/order",
        status_code=None,
        duration_ms=None,
        source_service="service_a",
        source_endpoint="/api/order",
        target_service="service_b",
        target_endpoint="/api/inventory",
    )

    try:
        response = requests.get(
            INVENTORY_URL,
            params=params,
            headers={"X-Trace-Id": trace_id},
            timeout=3.0,
        )
        duration_ms = round((time.time() - start_time) * 1000, 3)
        response.raise_for_status()

        write_log(
            level="INFO",
            event="downstream_call_completed",
            request_id=request_id,
            trace_id=trace_id,
            method="GET",
            endpoint="/api/order",
            status_code=response.status_code,
            duration_ms=duration_ms,
            source_service="service_a",
            source_endpoint="/api/order",
            target_service="service_b",
            target_endpoint="/api/inventory",
        )

        return response.json()

    except requests.RequestException as exc:
        duration_ms = round((time.time() - start_time) * 1000, 3)

        write_log(
            level="ERROR",
            event="downstream_call_failed",
            request_id=request_id,
            trace_id=trace_id,
            method="GET",
            endpoint="/api/order",
            status_code=502,
            duration_ms=duration_ms,
            source_service="service_a",
            source_endpoint="/api/order",
            target_service="service_b",
            target_endpoint="/api/inventory",
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise


@app.get("/health")
def health(request: Request):
    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "trace_id": request.state.trace_id,
        "request_id": request.state.request_id,
    }


@app.get("/api/order")
def create_order(
    request: Request,
    item_id: int = 1,
    simulate_b_slow: bool = False,
    simulate_b_error: bool = False,
):
    trace_id = request.state.trace_id
    request_id = request.state.request_id

    try:
        inventory_data = call_inventory_service(
            item_id=item_id,
            trace_id=trace_id,
            request_id=request_id,
            simulate_b_slow=simulate_b_slow,
            simulate_b_error=simulate_b_error,
        )

    except requests.RequestException as exc:
        return JSONResponse(
            status_code=502,
            content={
                "service": SERVICE_NAME,
                "api": "/api/order",
                "order_status": "failed",
                "reason": f"Inventory service unavailable: {exc}",
                "trace_id": trace_id,
                "request_id": request_id,
            },
        )

    return {
        "service": SERVICE_NAME,
        "api": "/api/order",
        "order_status": "success",
        "inventory_check": inventory_data,
        "trace_id": trace_id,
        "request_id": request_id,
    }
