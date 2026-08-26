import requests
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from otel_logging import (
    configure_json_logger,
    setup_tracing,
    span_context_fields,
    write_json_log,
)

SERVICE_NAME = "service_a"
INVENTORY_URL = "http://127.0.0.1:8001/api/inventory"

tracer = setup_tracing(SERVICE_NAME)
logger = configure_json_logger(SERVICE_NAME)

app = FastAPI(title="Day47 Service A - Trace Log Correlation")


def requests_request_hook(span, request_obj):
    write_json_log(
        logger=logger,
        service_name=SERVICE_NAME,
        level="INFO",
        event="downstream_call_started",
        message="Service A starts calling Service B.",
        span=span,
        source_service="service_a",
        source_endpoint="/api/order",
        target_service="service_b",
        target_endpoint="/api/inventory",
        http_method=request_obj.method,
        http_url=request_obj.url,
    )


def requests_response_hook(span, request_obj, response):
    write_json_log(
        logger=logger,
        service_name=SERVICE_NAME,
        level="INFO" if response.status_code < 500 else "ERROR",
        event="downstream_call_completed",
        message="Service A completed calling Service B.",
        span=span,
        source_service="service_a",
        source_endpoint="/api/order",
        target_service="service_b",
        target_endpoint="/api/inventory",
        http_method=request_obj.method,
        http_url=request_obj.url,
        status_code=response.status_code,
    )


RequestsInstrumentor().instrument(
    request_hook=requests_request_hook,
    response_hook=requests_response_hook,
)
# RequestsInstrumentor().instrument(...) 执行时，会在内存中动态修改（替换） requests 库的 Session.send 方法（这是所有 requests.get()、requests.post() 最终汇集的底层函数）。
# 它把原始的 send 方法包裹（Wrap） 了一层
# 把 request_hook=requests_request_hook 和 response_hook=requests_response_hook 传进去，相当于给 OpenTelemetry 的自动埋点引擎注册了两个“事件监听器”：
# request_hook：监听“请求即将发出”事件。
# response_hook：监听“响应刚刚收到”事件
# 从此以后，你的项目里任何地方（任何文件、任何函数）只要调用了 requests.get() 或 requests.post()，这两段钩子代码都会被自动执行


@app.get("/health")
def health():
    return {
        "service": SERVICE_NAME,
        "status": "ok",
    }


@app.get("/api/order")
def create_order(
    item_id: int = 1,
    simulate_b_slow: bool = False,
    simulate_b_error: bool = False,
):
    write_json_log(
        logger=logger,
        service_name=SERVICE_NAME,
        level="INFO",
        event="order_request_received",
        message="Service A received order request.",
        endpoint="/api/order",
        item_id=item_id,
    )

    try:
        response = requests.get(
            INVENTORY_URL,
            params={
                "item_id": item_id,
                "simulate_slow": simulate_b_slow,
                "simulate_error": simulate_b_error,
            },
            timeout=3.0,
        )
        response.raise_for_status()

    except requests.RequestException as exc:
        write_json_log(
            logger=logger,
            service_name=SERVICE_NAME,
            level="ERROR",
            event="order_failed",
            message="Order failed because downstream Service B failed.",
            endpoint="/api/order",
            status_code=502,
            error_type=type(exc).__name__,
            error_message=str(exc),
            source_service="service_a",
            target_service="service_b",
        )

        ids = span_context_fields()

        return JSONResponse(
            status_code=502,
            content={
                "service": SERVICE_NAME,
                "api": "/api/order",
                "order_status": "failed",
                "reason": f"Inventory service unavailable: {exc}",
                "trace_id": ids["trace_id"],
                "span_id": ids["span_id"],
            },
        )

    inventory_data = response.json()

    write_json_log(
        logger=logger,
        service_name=SERVICE_NAME,
        level="INFO",
        event="order_completed",
        message="Order completed successfully.",
        endpoint="/api/order",
        status_code=200,
        item_id=item_id,
    )

    ids = span_context_fields()

    return {
        "service": SERVICE_NAME,
        "api": "/api/order",
        "order_status": "success",
        "inventory_check": inventory_data,
        "trace_id": ids["trace_id"],
        "span_id": ids["span_id"],
    }


FastAPIInstrumentor.instrument_app(app)
