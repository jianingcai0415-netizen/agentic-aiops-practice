import random
import time
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,  # Counter（计数器）：只能增加，从不减少
    Gauge,
    Histogram,
    # Histogram（直方图）在监控中的核心作用，就是用来统计和分析“一组数值”的分布情况，尤其擅长回答 “大多数数值落在哪个范围里
    generate_latest,
)

SERVICE_NAME = "service_a"
SERVICE_VERSION = "day37"

app = FastAPI(
    title="Day37 Service A with Instrumentation",
    version="0.1.0",
)


service_info = Gauge(
    "aiops_service_info",
    "Static service metadata exposed for Prometheus.",
    ["service", "version"],
)

service_health_status = Gauge(
    "aiops_service_health_status",
    "Service health status. 1 means healthy, 0 means unhealthy.",
    ["service"],
)

http_requests_total = Counter(
    "aiops_http_requests_total",
    "Total HTTP requests received.",
    ["service", "method", "endpoint", "http_status"],
)

http_errors_total = Counter(
    "aiops_http_errors_total",
    "Total HTTP server errors and unhandled exceptions.",
    ["service", "method", "endpoint", "http_status", "error_type"],
)

business_failures_total = Counter(
    "aiops_business_failures_total",
    "Total business-level failures with HTTP 200 response.",
    ["service", "endpoint", "reason"],
)

http_in_progress_requests = Gauge(
    "aiops_http_in_progress_requests",
    "Current number of HTTP requests being processed.",
    ["service", "method", "endpoint"],
)

http_request_duration_seconds = Histogram(
    "aiops_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    ["service", "method", "endpoint", "http_status"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0),
)


service_info.labels(
    service=SERVICE_NAME,
    version=SERVICE_VERSION,
).set(1)

service_health_status.labels(
    service=SERVICE_NAME,
).set(1)


def get_endpoint_label(request: Request) -> str:
    return request.url.path


@app.middleware("http")
async def collect_http_metrics(request: Request, call_next):
    method = request.method
    endpoint = get_endpoint_label(request)
    start_time = time.perf_counter()

    http_status = "500"
    error_type = ""

    http_in_progress_requests.labels(
        service=SERVICE_NAME,
        method=method,
        endpoint=endpoint,
    ).inc()

    try:
        response = await call_next(request)
        http_status = str(response.status_code)

        if response.status_code >= 500:
            error_type = "server_error"

        return response

    except Exception:
        http_status = "500"
        error_type = "unhandled_exception"
        raise

    finally:
        duration_seconds = time.perf_counter() - start_time

        http_in_progress_requests.labels(
            service=SERVICE_NAME,
            method=method,
            endpoint=endpoint,
        ).dec()

        http_requests_total.labels(
            service=SERVICE_NAME,
            method=method,
            endpoint=endpoint,
            http_status=http_status,
        ).inc()

        http_request_duration_seconds.labels(
            service=SERVICE_NAME,
            method=method,
            endpoint=endpoint,
            http_status=http_status,
        ).observe(duration_seconds)

        if error_type:  # 空字符串就是false，反之就是true
            http_errors_total.labels(
                service=SERVICE_NAME,
                method=method,
                endpoint=endpoint,
                http_status=http_status,
                error_type=error_type,
            ).inc()


@app.get("/health")
def health() -> dict:
    service_health_status.labels(service=SERVICE_NAME).set(1)

    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/order")
def create_order(
    item_id: int = 1,
    simulate_fail: bool = False,
    simulate_slow: bool = False,
    force_http_error: bool = False,
) -> dict:
    if simulate_slow:
        time.sleep(random.uniform(0.3, 1.2))

    if force_http_error:
        raise HTTPException(
            status_code=500,
            detail="Intentional HTTP 500 for metrics demo.",
        )

    order_id = str(uuid4())

    if simulate_fail:
        business_failures_total.labels(
            service=SERVICE_NAME,
            endpoint="/api/order",
            reason="inventory_unavailable",
        ).inc()

        return {
            "service": SERVICE_NAME,
            "api": "/api/order",
            "order_id": order_id,
            "item_id": item_id,
            "order_status": "failed",
            "reason": "inventory service unavailable",
            "timestamp": datetime.now().isoformat(),
        }

    return {
        "service": SERVICE_NAME,
        "api": "/api/order",
        "order_id": order_id,
        "item_id": item_id,
        "order_status": "success",
        "message": "order created",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/metrics")
def metrics() -> Response:
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
