import json
import logging
import os
import random
import time
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request

SERVICE_NAME = "service_b"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s %(message)s",
)
#basicConfig 是 Python logging 模块的基础配置入口,规定了所有日志的输出格式、打印级别和输出目的地
#level=logging.INFO：设置日志输出的最低级别,DEBUG（调试） < INFO（信息） < WARNING（警告） < ERROR（错误） < CRITICAL（致命）
#设置为 INFO 意味着：只有级别 INFO 及以上的日志（包括 INFO、WARNING、ERROR、CRITICAL）才会被打印出来。logger.debug() 不会显示
#%(asctime)s：人类可读的时间戳（如 2026-07-20 17:30:45,123，包含毫秒）。
#[%(levelname)s]：日志级别（如 INFO、ERROR）。
#%(name)s：日志记录器的名称（就是你下面用 getLogger 指定的 SERVICE_NAME）。
#%(message)s：你实际要记录的具体内容。
logger = logging.getLogger(SERVICE_NAME)
#logging.getLogger(name)：这是一个工厂函数。如果名为 SERVICE_NAME 的日志记录器不存在，它会创建一个；如果已经存在（比如跨模块调用），它会返回同一个实例

app = FastAPI(title="Day33 Service B - Inventory Service")

#**fields（双星号解包）：这是一个可变关键字参数。它会把所有没在函数签名里明确定义（level 和 event 以外）的关键字参数，全部打包成一个字典。
def log_event(level: int, event: str, **fields) -> None:
    payload = {
        "service": SERVICE_NAME,
        "event": event,
        **fields,
        #**fields（关键语法）：这是字典解包操作符。它把 fields 字典里的所有键值对“展开”，并合并到外面的 payload 字典里
    }
    logger.log(level, json.dumps(payload, ensure_ascii=False))
    #log(level, msg, *args, **kwargs):*args（可变位置参数 —— 动态填充 msg 里的 %s）;**kwargs（可变关键字参数 —— 扩展控制开关）


def read_float_env(name: str, default: float) -> float:
    raw_value = os.getenv(name)

    if raw_value is None:
        return default

    try:
        return float(raw_value)
    except ValueError:
        log_event(
            logging.WARNING,
            "invalid_env_value",
            env_name=name,
            env_value=raw_value,
            fallback=default,
        )
        return default


def get_fault_config() -> dict:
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
async def log_requests(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or str(uuid4())
    request.state.trace_id = trace_id
    #request.state 是 FastAPI的一个“请求级临时储物柜”
    #中间件里，用 request.state.任意名字 = 值 写进去,在后面的路由函数（比如 check_inventory）里，用 trace_id = request.state.trace_id 取出来。
    #生命周期：它只存在于当前请求的上下文。当 return response 执行完毕后，这个 request 对象会被 Python 垃圾回收，state 里的数据也随之消失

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
        #logger.exception() 是 Python logging 模块中专属于“异常捕获块”的特殊方法,强制以 ERROR 级别输出日志
        #它除了打印你传入的 msg（你的 JSON 字符串）之外，自动把当前作用域内正在处理的异常堆栈（Traceback）提取出来，并逐行打印到日志的末尾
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
        raise#这是一个 “重新抛出语句”,把刚才被 except 捕获的那个异常，原封不动地再次抛出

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
        "fault_config": get_fault_config(),
        "trace_id": request.state.trace_id,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/inventory")
def check_inventory(request: Request, item_id: int = 1):
    trace_id = request.state.trace_id
    fault_config = get_fault_config()

    error_rate = fault_config["error_rate"]
    delay_rate = fault_config["delay_rate"]
    max_delay = fault_config["max_delay"]

    if random.random() < error_rate:
        log_event(
            logging.ERROR,
            "fault_injected",
            fault_type="http_500",
            item_id=item_id,
            error_rate=error_rate,
            trace_id=trace_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Inventory database connection lost randomly.",
        )

    delay_seconds = 0.0

    if random.random() < delay_rate:
        delay_seconds = round(random.uniform(0.5, max_delay), 3)

        log_event(
            logging.WARNING,
            "fault_injected",
            fault_type="latency",
            item_id=item_id,
            delay_seconds=delay_seconds,
            delay_rate=delay_rate,
            trace_id=trace_id,
        )

        time.sleep(delay_seconds)

    stock_remaining = random.randint(10, 100)

    log_event(
        logging.INFO,
        "inventory_checked",
        item_id=item_id,
        stock_remaining=stock_remaining,
        delay_seconds=delay_seconds,
        trace_id=trace_id,
    )

    return {
        "service": SERVICE_NAME,
        "api": "/api/inventory",
        "item_id": item_id,
        "stock_remaining": stock_remaining,
        "status": "sufficient",
        "delay_seconds": delay_seconds,
        "fault_config": fault_config,
        "trace_id": trace_id,
        "timestamp": datetime.now().isoformat(),
    }
