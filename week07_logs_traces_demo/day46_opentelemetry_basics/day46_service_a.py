import time

import requests
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry.propagate import inject
from opentelemetry.trace import SpanKind, Status, StatusCode
from otel_common import setup_tracing, trace_ids

# inject：这个函数也来自外部，依赖于你之前设置的 set_global_textmap（W3C 传播器）。它的作用是：把一个字典（headers）当作“画板”，
# 把当前追踪上下文（trace_id, span_id）按照 W3C 标准画成 traceparent 字段，写入这个字典。
SERVICE_NAME = "service_a"
INVENTORY_URL = "http://127.0.0.1:8001/api/inventory"

tracer = setup_tracing(SERVICE_NAME)
app = FastAPI(title="Day46 Service A - OpenTelemetry Basics")


@app.get("/health")
def health():
    return {
        "service": SERVICE_NAME,
        "status": "ok",
    }


def call_inventory_service(
    item_id: int,
    simulate_b_slow: bool,
    simulate_b_error: bool,
) -> dict:
    with tracer.start_as_current_span(  # 这是“记录员”（tracer）的一个方法。作用：创建并激活一个新的 Span（操作记录）
        "service_a HTTP CLIENT -> service_b /api/inventory",  # Span 的名称
        kind=SpanKind.CLIENT,  # SpanKind 是一个枚举类。CLIENT 代表“这是一个发往远程服务的客户端请求”
    ) as span:
        # span.set_attribute(key, value)：这是 Span 对象的一个方法。
        # 作用：给当前操作记录添加键值对元数据。在 Jaeger 中，这些会显示在 Span 的详情面板里，方便你排查参数问题
        span.set_attribute("service.name", SERVICE_NAME)
        span.set_attribute("peer.service", "service_b")
        span.set_attribute("http.method", "GET")
        span.set_attribute("http.url", INVENTORY_URL)
        span.set_attribute("http.target", "/api/inventory")
        span.set_attribute("inventory.item_id", item_id)

        headers = {}

        # 把当前 trace_id 和当前 span_id 注入 HTTP Header。
        # Service B 收到后会从 traceparent 中 extract 出上下文。
        inject(headers)  # inject 是一个函数，它接收一个可变字典作为参数
        # inject 函数内部会调用 trace.get_current_span() 获取当前正在激活的 Span（也就是我们刚才用 with 创建的那个）。
        # 提取这个 Span 的 trace_id 和 span_id。
        # 根据 W3C TraceContext 标准，将它们格式化为 00-<trace_id>-<span_id>-01 格式的字符串。
        # 将这个字符串作为值，写入传入的 headers 字典的键 "traceparent" 中。
        # 执行后结果：headers 变成了 {"traceparent": "00-a1b2...-c3d4...-01"}。
        # 再也不用像之前那样手动写 headers={"X-Trace-Id": trace_id} 了，全自动标准化注入

        try:
            response = requests.get(
                INVENTORY_URL,
                params={
                    "item_id": item_id,
                    "simulate_slow": simulate_b_slow,
                    "simulate_error": simulate_b_error,
                },
                headers=headers,
                timeout=3.0,
            )

            span.set_attribute("http.status_code", response.status_code)
            response.raise_for_status()
            return response.json()

        except requests.RequestException as exc:
            span.set_attribute("http.status_code", 502)
            span.set_status(Status(StatusCode.ERROR, str(exc)))
            # Status：这是一个类，用来描述 Span 的最终执行结果;span.set_status(...)：调用 Span 的方法，把“错误状态”写入记录
            span.record_exception(exc)
            raise


@app.get("/api/order")
def create_order(
    request: Request,
    item_id: int = 1,
    simulate_b_slow: bool = False,
    simulate_b_error: bool = False,
):
    with tracer.start_as_current_span(
        "service_a HTTP GET /api/order",
        kind=SpanKind.SERVER,  # SpanKind 是一个枚举类，SERVER 表示这个 Span 代表接收并处理一个远程请求的服务端
    ) as span:
        span.set_attribute("service.name", SERVICE_NAME)
        span.set_attribute("http.method", "GET")
        span.set_attribute("http.route", "/api/order")
        span.set_attribute("order.item_id", item_id)

        start_time = time.time()

        try:
            inventory_data = call_inventory_service(
                item_id=item_id,
                simulate_b_slow=simulate_b_slow,
                simulate_b_error=simulate_b_error,
            )

        except requests.RequestException as exc:
            duration_ms = round((time.time() - start_time) * 1000, 3)

            span.set_attribute("http.status_code", 502)
            span.set_attribute("duration_ms", duration_ms)
            span.set_status(Status(StatusCode.ERROR, "downstream service_b failed"))
            span.record_exception(exc)

            ids = trace_ids()

            return JSONResponse(
                status_code=502,
                content={
                    "service": SERVICE_NAME,
                    "api": "/api/order",
                    "order_status": "failed",
                    "reason": f"Inventory service unavailable: {exc}",
                    "duration_ms": duration_ms,
                    "trace_id": ids["trace_id"],
                    "span_id": ids["span_id"],
                },
            )

        duration_ms = round((time.time() - start_time) * 1000, 3)

        span.set_attribute("http.status_code", 200)
        span.set_attribute("duration_ms", duration_ms)
        span.set_attribute("order.status", "success")

        ids = trace_ids()

        return {
            "service": SERVICE_NAME,
            "api": "/api/order",
            "order_status": "success",
            "duration_ms": duration_ms,
            "inventory_check": inventory_data,
            "trace_id": ids["trace_id"],
            "span_id": ids["span_id"],
        }
