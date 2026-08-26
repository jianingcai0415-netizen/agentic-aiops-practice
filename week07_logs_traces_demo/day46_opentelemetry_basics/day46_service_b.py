import random
import time

from fastapi import FastAPI, HTTPException, Request
from opentelemetry import trace
from opentelemetry.propagate import extract
from opentelemetry.trace import SpanKind, Status, StatusCode
from otel_common import setup_tracing, trace_ids

SERVICE_NAME = "service_b"

tracer = setup_tracing(SERVICE_NAME)
app = FastAPI(title="Day46 Service B - OpenTelemetry Basics")


@app.get("/health")
def health():
    return {
        "service": SERVICE_NAME,
        "status": "ok",
    }


@app.get("/api/inventory")
def check_inventory(
    request: Request,
    item_id: int = 1,
    simulate_slow: bool = False,
    simulate_error: bool = False,
):
    # 从 Service A 传来的 HTTP Header 里提取 traceparent。
    # extract：这是从 opentelemetry.propagate 模块导入的函数。它和 inject 是“读写”配对关系
    # dict(request.headers)。FastAPI 的 request.headers 是一个特殊对象，我们用 dict() 把它转成普通字典，方便 extract 读取。
    # extract 内部会查看这个字典里有没有 traceparent 这个键。
    # 如果有（比如 "traceparent": "00-a1b2...-c3d4...-01"），它会按照 W3C 标准解析这个字符串，还原出 trace_id 和 span_id，并封装成一个 SpanContext 对象。
    # 如果没有（比如是第一个服务，没人给它传），则返回 None 或一个“空”的上下文。
    # 赋值：parent_context 变量指向这个解析出来的上下文对象（或被解析为 None）
    parent_context = extract(dict(request.headers))

    with tracer.start_as_current_span(
        "service_b HTTP GET /api/inventory",
        context=parent_context,  # 把第 38 行提取到的上游上下文作为父级上下文传入
        # 如果 parent_context 有效（即 service_a 传了 traceparent），那么新创建的 Span 会继承它的 trace_id，
        # 并且把 parent_context 里记录的 span_id 作为自己的 parent_span_id。在追踪树中，service_b 的这个 Span 就会挂在 service_a 发出的那个客户端 Span 下面。
        # 如果 parent_context 是 None，OpenTelemetry 会把它当作根
        kind=SpanKind.SERVER,
    ) as span:
        span.set_attribute("service.name", SERVICE_NAME)
        span.set_attribute("http.method", "GET")
        span.set_attribute("http.route", "/api/inventory")
        span.set_attribute("inventory.item_id", item_id)

        if simulate_slow:
            span.add_event("simulate slow inventory query")
            time.sleep(1.2)

        if simulate_error:
            span.set_attribute("http.status_code", 500)
            span.set_status(Status(StatusCode.ERROR, "inventory database error"))
            span.record_exception(RuntimeError("Inventory database connection lost"))
            raise HTTPException(
                status_code=500,
                detail="Inventory database connection lost.",
            )

        stock = random.randint(10, 100)

        span.set_attribute("http.status_code", 200)
        span.set_attribute("inventory.stock_remaining", stock)

        ids = trace_ids()

        return {
            "service": SERVICE_NAME,
            "api": "/api/inventory",
            "item_id": item_id,
            "stock_remaining": stock,
            "status": "sufficient",
            "trace_id": ids["trace_id"],
            "span_id": ids["span_id"],
        }
