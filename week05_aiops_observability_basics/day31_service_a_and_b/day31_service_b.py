import random
import time
from datetime import datetime

from fastapi import FastAPI, Request

app = FastAPI(
    title="Service B - Inventory Service",
    version="0.1.0",
)


@app.middleware("http")
async def record_request_latency(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start_time
    duration_ms = round(duration * 1000, 2)

    response.headers["X-Process-Time-Ms"] = str(duration_ms)

    print(
        {
            "service": "service_b",
            "event": "request_finished",
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "trace_id": request.headers.get("X-Trace-Id"),
        }
    )

    return response


@app.get("/health")
def health() -> dict:
    return {
        "service": "service_b",
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/inventory")
def check_inventory(request: Request, item_id: int = 1) -> dict:
    stock_remaining = random.randint(10, 100)

    return {
        "service": "service_b",
        "api": "/api/inventory",
        "item_id": item_id,
        "stock_remaining": stock_remaining,
        "status": "sufficient",
        "trace_id": request.headers.get("X-Trace-Id"),
        "timestamp": datetime.now().isoformat(),
    }
