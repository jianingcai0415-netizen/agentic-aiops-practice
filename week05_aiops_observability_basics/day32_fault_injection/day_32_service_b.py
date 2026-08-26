import os
import random
import time
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request

app = FastAPI(
    title="Service B - Inventory Service",
    version="0.2.0",
)


def read_float_env(name: str, default: float) -> float:
    """
    从环境变量读取 float 配置。

    环境变量读出来永远是字符串，所以需要转成 float。
    如果用户填了非法值，就使用默认值兜底。
    """

    raw_value = os.getenv(
        name
    )  # os.getenv(key, default=None):key（必填）：你要查找的环境变量的名字

    if raw_value is None:
        return default

    try:
        return float(raw_value)
    except ValueError:
        print(
            {
                "event": "invalid_env_value",
                "env_name": name,
                "raw_value": raw_value,
                "fallback": default,
            }
        )
        return default


def get_fault_config() -> dict:
    """
    读取故障注入配置。

    ERROR_RATE:
        返回 500 错误的概率。
        例如 0.3 表示 30% 请求返回 500。

    DELAY_RATE:
        发生延迟的概率。
        例如 0.5 表示 50% 请求会 sleep。

    MAX_DELAY:
        最大延迟秒数。
        例如 3.0 表示最多 sleep 3 秒。
    """

    error_rate = read_float_env("ERROR_RATE", 0.0)
    delay_rate = read_float_env("DELAY_RATE", 0.0)
    max_delay = read_float_env("MAX_DELAY", 2.0)

    error_rate = max(0.0, min(error_rate, 1.0))
    delay_rate = max(0.0, min(delay_rate, 1.0))
    max_delay = max(0.0, max_delay)

    return {
        "error_rate": error_rate,
        "delay_rate": delay_rate,
        "max_delay": max_delay,
    }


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
    config = get_fault_config()

    return {
        "service": "service_b",
        "status": "ok",
        "fault_config": config,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/inventory")
def check_inventory(request: Request, item_id: int = 1) -> dict:
    config = get_fault_config()

    error_rate = config["error_rate"]
    delay_rate = config["delay_rate"]
    max_delay = config["max_delay"]

    trace_id = request.headers.get("X-Trace-Id")

    if random.random() < error_rate:
        print(
            {
                "service": "service_b",
                "event": "fault_injected",
                "fault_type": "http_500",
                "error_rate": error_rate,
                "trace_id": trace_id,
            }
        )

        raise HTTPException(
            status_code=500,
            detail="Inventory database connection lost randomly.",
        )
    # raise 是 Python 的内置关键字（Keyword），它的唯一物理作用是：强制中断当前函数的正常执行流程，立即向上层抛出一个异常对象
    # HTTPException必须先在文件顶部导入它,HTTPException(...)：生成一个具体的 HTTPException 对象，这个对象内部记录了“错误码是多少”、“错误信息是什么”
    delay_seconds = 0.0

    if random.random() < delay_rate:
        delay_seconds = round(random.uniform(0.5, max_delay), 3)

        print(
            {
                "service": "service_b",
                "event": "fault_injected",
                "fault_type": "latency",
                "delay_seconds": delay_seconds,
                "delay_rate": delay_rate,
                "trace_id": trace_id,
            }
        )

        time.sleep(delay_seconds)

    stock_remaining = random.randint(10, 100)

    return {
        "service": "service_b",
        "api": "/api/inventory",
        "item_id": item_id,
        "stock_remaining": stock_remaining,
        "status": "sufficient",
        "delay_seconds": delay_seconds,
        "fault_config": config,
        "trace_id": trace_id,
        "timestamp": datetime.now().isoformat(),
    }
