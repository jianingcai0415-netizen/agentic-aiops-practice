import json
import logging
import time
from datetime import datetime
from uuid import uuid4

import requests
from fastapi import FastAPI, Request

SERVICE_NAME = "service_a"
SERVICE_B_BASE_URL = "http://127.0.0.1:8001"
INVENTORY_TIMEOUT_SECONDS = 3.0


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s %(message)s",
)

logger = logging.getLogger(SERVICE_NAME)

app = FastAPI(title="Day33 Service A - Order Service")


def log_event(level: int, event: str, **fields) -> None:
    payload = {
        "service": SERVICE_NAME,
        "event": event,
        **fields,
    }
    logger.log(level, json.dumps(payload, ensure_ascii=False))


@app.middleware("http")
async def log_requests(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or str(uuid4())
    request.state.trace_id = trace_id

    start_time = time.perf_counter()

    log_event(
        logging.INFO,
        "request_started",
        method=request.method,
        path=request.url.path,
        trace_id=trace_id,
    )

    try:
        response = await call_next(request)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        logger.exception(
            json.dumps(
                {
                    "service": SERVICE_NAME,
                    "event": "request_failed",
                    "method": request.method,
                    "path": request.url.path,
                    "trace_id": trace_id,
                    "duration_ms": duration_ms,
                    "error": str(exc),
                },
                ensure_ascii=False,
            )
        )
        raise

    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

    response.headers["X-Trace-Id"] = trace_id
    response.headers["X-Process-Time-Ms"] = str(duration_ms)

    log_level = logging.INFO
    if response.status_code >= 500:
        log_level = logging.ERROR
    elif response.status_code >= 400:
        log_level = logging.WARNING

    log_event(
        log_level,
        "request_finished",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
        trace_id=trace_id,
    )

    return response


@app.get("/health")
def health(request: Request):
    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "trace_id": request.state.trace_id,
        "timestamp": datetime.now().isoformat(),
    }


def call_inventory_service(item_id: int, trace_id: str) -> dict:
    url = f"{SERVICE_B_BASE_URL}/api/inventory"

    log_event(
        logging.INFO,
        "downstream_call_started",
        target_service="service_b",
        target_api="/api/inventory",
        item_id=item_id,
        trace_id=trace_id,
    )

    start_time = time.perf_counter()

    try:
        response = requests.get(
            url,
            params={"item_id": item_id},
            headers={"X-Trace-Id": trace_id},
            timeout=INVENTORY_TIMEOUT_SECONDS,
        )

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        log_level = logging.INFO
        if response.status_code >= 500:
            log_level = logging.ERROR
        elif response.status_code >= 400:
            log_level = logging.WARNING

        log_event(
            log_level,
            "downstream_call_finished",
            target_service="service_b",
            target_api="/api/inventory",
            target_status_code=response.status_code,
            duration_ms=duration_ms,
            trace_id=trace_id,
        )

        response.raise_for_status()
        # 自动检查 HTTP 响应的状态码，如果状态码表示“失败”（4xx 或 5xx），就立刻抛出一个异常；如果表示“成功”（2xx），则什么都不做(返回None)，让程序继续往下走。
        return response.json()

    except requests.Timeout as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        log_event(
            logging.ERROR,
            "downstream_timeout",
            target_service="service_b",
            timeout_seconds=INVENTORY_TIMEOUT_SECONDS,
            duration_ms=duration_ms,
            trace_id=trace_id,
            error=str(exc),
        )
        raise  # 记录并重新抛出，存进日志系统；重新抛出确保业务语义不被破坏，调用方（/api/order）依然能够按照“下游超时”的逻辑去处理

    except requests.ConnectionError as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        log_event(
            logging.ERROR,
            "downstream_connection_error",
            target_service="service_b",
            duration_ms=duration_ms,
            trace_id=trace_id,
            error=str(exc),
        )
        raise

    except requests.RequestException as exc:
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        log_event(
            logging.ERROR,
            "downstream_request_error",
            target_service="service_b",
            duration_ms=duration_ms,
            trace_id=trace_id,
            error=str(exc),
        )
        raise


@app.get("/api/order")
def create_order(request: Request, item_id: int = 1):
    trace_id = request.state.trace_id
    order_id = str(uuid4())

    try:
        inventory_data = call_inventory_service(item_id=item_id, trace_id=trace_id)

    except requests.RequestException as exc:
        log_event(
            logging.ERROR,
            "order_failed",
            order_id=order_id,
            item_id=item_id,
            trace_id=trace_id,
            reason=str(exc),
        )

        return {
            "service": SERVICE_NAME,
            "api": "/api/order",
            "order_id": order_id,
            "item_id": item_id,
            "order_status": "failed",
            "reason": f"Inventory service unavailable: {str(exc)}",
            "trace_id": trace_id,
            "timestamp": datetime.now().isoformat(),
        }

    log_event(
        logging.INFO,
        "order_created",
        order_id=order_id,
        item_id=item_id,
        trace_id=trace_id,
    )

    return {
        "service": SERVICE_NAME,
        "api": "/api/order",
        "order_id": order_id,
        "item_id": item_id,
        "order_status": "success",
        "inventory_check": inventory_data,
        "trace_id": trace_id,
        "timestamp": datetime.now().isoformat(),
    }
