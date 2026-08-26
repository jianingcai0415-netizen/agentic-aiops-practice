import time
from datetime import datetime
from uuid import uuid4

import requests
from fastapi import FastAPI, Request

app = FastAPI(
    title="Service A - Order Service",
    version="0.2.0",
)


SERVICE_B_BASE_URL = "http://127.0.0.1:8001"
INVENTORY_TIMEOUT_SECONDS = 3.0


@app.middleware("http")
async def record_request_latency(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start_time
    duration_ms = round(duration * 1000, 2)

    response.headers["X-Process-Time-Ms"] = str(duration_ms)

    print(
        {
            "service": "service_a",
            "event": "request_finished",
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        }
    )

    return response


@app.get("/health")
def health() -> dict:
    return {
        "service": "service_a",
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
    }


def call_inventory_service(item_id: int, trace_id: str) -> dict:
    inventory_url = f"{SERVICE_B_BASE_URL}/api/inventory"

    response = requests.get(
        inventory_url,
        params={"item_id": item_id},
        headers={"X-Trace-Id": trace_id},
        timeout=INVENTORY_TIMEOUT_SECONDS,
    )

    response.raise_for_status()
    # 检查 HTTP 响应状态码。如果状态码是 200-299，什么都不做，继续下一行。如果是 404（找不到）、500（下游内部错误），它会立即抛出一个 HTTPError 异常

    return response.json()


@app.get("/api/order")
def create_order(item_id: int = 1) -> dict:
    order_id = str(uuid4())
    trace_id = str(uuid4())

    try:
        inventory_data = call_inventory_service(
            item_id=item_id,
            trace_id=trace_id,
        )

    except requests.Timeout:
        return {
            "service": "service_a",
            "api": "/api/order",
            "order_id": order_id,
            "item_id": item_id,
            "order_status": "failed",
            "reason": "inventory service timeout",
            "trace_id": trace_id,
            "timestamp": datetime.now().isoformat(),
        }

    except requests.ConnectionError:
        return {
            "service": "service_a",
            "api": "/api/order",
            "order_id": order_id,
            "item_id": item_id,
            "order_status": "failed",
            "reason": "inventory service connection error",
            "trace_id": trace_id,
            "timestamp": datetime.now().isoformat(),
        }

    except requests.RequestException as e:
        return {
            "service": "service_a",
            "api": "/api/order",
            "order_id": order_id,
            "item_id": item_id,
            "order_status": "failed",
            "reason": f"inventory service unavailable: {str(e)}",
            "trace_id": trace_id,
            "timestamp": datetime.now().isoformat(),
        }

    return {
        "service": "service_a",
        "api": "/api/order",
        "order_id": order_id,
        "item_id": item_id,
        "order_status": "success",
        "inventory_check": inventory_data,
        "trace_id": trace_id,
        "timestamp": datetime.now().isoformat(),
    }
