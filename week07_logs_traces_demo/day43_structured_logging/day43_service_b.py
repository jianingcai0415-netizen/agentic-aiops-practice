import json
import logging
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request

SERVICE_NAME = "service_b"
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(logging.INFO)
logger.propagate = False
# 默认情况下，日志消息会向上传播给父日志器（最终到根日志器）。
# 设为 False 后，消息将不再传递给上级日志器，避免重复记录或受根日志器配置影响。这是为了确保该 logger 只使用下面自定义的处理器。

if not logger.handlers:  # 检查当前 logger 是否已经添加过处理器（handlers）
    formatter = logging.Formatter("%(message)s")

    file_handler = logging.FileHandler(LOG_DIR / "service_b.jsonl", encoding="utf-8")
    file_handler.setFormatter(formatter)
    # 将前面创建的 formatter 绑定到 file_handler，使得写入文件时使用 "%(message)s" 格式。

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    # 将文件处理器添加到 logger 中，此后通过 logger.info() 等记录的消息会写入 service_b.jsonl 文件
    logger.addHandler(console_handler)
    # 将控制台处理器添加到 logger 中，消息同时也会打印到控制台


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
    # getattr() 是 Python 内置函数，作用是通过字符串名字去对象里取属性
    # logger.log 收到整数 20 和 JSON 字符串后,级别过滤,寻找管道(file_handler 和 console_handler),格式化并输出


app = FastAPI(title="Day43 Service B - Inventory")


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


@app.get("/health")
def health(request: Request):
    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "trace_id": request.state.trace_id,
        "request_id": request.state.request_id,
    }


@app.get("/api/inventory")
def check_inventory(
    request: Request,
    item_id: int = 1,
    simulate_slow: bool = False,
    simulate_error: bool = False,
):
    if simulate_slow:
        time.sleep(1.2)

    if simulate_error:
        raise HTTPException(
            status_code=500,
            detail="Inventory database connection lost.",
        )

    return {
        "service": SERVICE_NAME,
        "api": "/api/inventory",
        "item_id": item_id,
        "stock_remaining": random.randint(10, 100),
        "status": "sufficient",
        "trace_id": request.state.trace_id,
        "request_id": request.state.request_id,
    }
