import random
import time

from fastapi import FastAPI, HTTPException, Request
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.trace import Status, StatusCode
from otel_logging import configure_json_logger, setup_tracing, write_json_log

SERVICE_NAME = "service_b"

tracer = setup_tracing(SERVICE_NAME)
logger = configure_json_logger(SERVICE_NAME)

app = FastAPI(title="Day47 Service B - Trace Log Correlation")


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
    write_json_log(
        logger=logger,
        service_name=SERVICE_NAME,
        level="INFO",
        event="inventory_request_received",
        message="Service B received inventory request.",
        endpoint="/api/inventory",
        item_id=item_id,
    )

    with tracer.start_as_current_span("inventory_db_lookup") as span:
        # kind 未指定：默认是 SpanKind.INTERNAL（内部操作），
        # 表示“这不是跨服务的客户端/服务端调用，只是服务内部的函数处理”。这里用来模拟数据库查询是合适的
        span.set_attribute("db.system", "mock_inventory_db")
        span.set_attribute("inventory.item_id", item_id)

        write_json_log(
            logger=logger,
            service_name=SERVICE_NAME,
            level="INFO",
            event="inventory_db_lookup_started",
            message="Start checking inventory database.",
            endpoint="/api/inventory",
            item_id=item_id,
            span=span,
        )

        if simulate_slow:
            span.add_event("simulate slow database query")
            time.sleep(1.2)

        if simulate_error:
            error = RuntimeError("Inventory database timeout.")
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, str(error)))

            write_json_log(
                logger=logger,
                service_name=SERVICE_NAME,
                level="ERROR",
                event="inventory_db_lookup_failed",
                message="Inventory database timeout.",
                endpoint="/api/inventory",
                status_code=500,
                error_type=type(error).__name__,
                error_message=str(error),
                span=span,
            )

            raise HTTPException(
                status_code=500,
                detail="Inventory database timeout.",
            )

        stock = random.randint(10, 100)
        span.set_attribute("inventory.stock_remaining", stock)

        write_json_log(
            logger=logger,
            service_name=SERVICE_NAME,
            level="INFO",
            event="inventory_db_lookup_completed",
            message="Inventory database lookup completed.",
            endpoint="/api/inventory",
            status_code=200,
            item_id=item_id,
            stock_remaining=stock,
            span=span,
        )

    return {
        "service": SERVICE_NAME,
        "api": "/api/inventory",
        "item_id": item_id,
        "stock_remaining": stock,
        "status": "sufficient",
    }


FastAPIInstrumentor.instrument_app(app)
# 会在你的 FastAPI 应用启动时，动态修改（Monkey-patch） FastAPI 的 ASGI 应用层。它在所有路由函数的最外层插入了一个 ASGI 中间件（Middleware）。
# 对于每一个进入 service_b 的 HTTP 请求，这个中间件会强制自动执行以下 3 个物理动作
# 1、自动注入 extract（拆包）：
# 它自动读取 request.headers，查找 traceparent 头。
# 自动调用 extract，将上游（service_a）传来的 trace_id 和 span_id 还原成 SpanContext。
# 2、自动创建 SERVER 根 Span：
# 它会自动调用 tracer.start_as_current_span，创建一个 SpanKind.SERVER 的 Span。
# context 参数：自动传入第 1 步提取出的 SpanContext。因此，这个 SERVER Span 的父级就是 service_a 的 CLIENT Span。
# Span 名称：自动生成，通常为 HTTP GET /api/inventory 或类似的格式。
# 3、自动记录 HTTP 标准属性：
# 它会自动执行 span.set_attribute("http.method", "GET")、span.set_attribute("http.route", "/api/inventory")、
# span.set_attribute("http.status_code", 200) 等标准字段，你不需要再手写这些重复代码。
# 4、自动结束 Span：
# 当路由函数返回或抛出异常时，这个中间件会自动结束该 SERVER Span，并计算总耗时，交给导出器（ConsoleSpanExporter 或 Jaeger）。
