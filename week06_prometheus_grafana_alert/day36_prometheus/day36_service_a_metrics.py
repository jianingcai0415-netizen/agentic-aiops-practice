from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest

# Gauge 是最直观的指标类型，用来记录一个可以随时上下波动的数值
# generate_latest() 是一个核心函数，它的任务是把当前注册的所有指标的数据，收集并格式化成 Prometheus 服务器能够解析的标准文本格式
# CONTENT_TYPE_LATEST 是一个常量字符串,它定义了 Prometheus 标准文本格式对应的 HTTP Content-Type 头


SERVICE_NAME = "service_a"
SERVICE_VERSION = "day36"


app = FastAPI(
    title="Day36 Service A with Prometheus Metrics",
    version="0.1.0",
)


service_info = Gauge(
    # 这行代码执行时，Python 会在内存中创建一个 Gauge 对象，并自动向 Prometheus 客户端的全局注册表（REGISTRY）注册
    "aiops_service_info",  # 该指标在 Prometheus 中的唯一标识名。访问 /metrics 时，Prometheus 会以此名字作为键名输出：aiops_service_info{...} 1
    "Static service metadata exposed for Prometheus.",  # 指标的描述文本（HELP）
    ["service", "version"],  # 指标的描述文本（HELP）
)

service_health_status = Gauge(
    "aiops_service_health_status",
    "Service health status. 1 means healthy, 0 means unhealthy.",
    ["service"],
)


service_info.labels(
    service=SERVICE_NAME,
    version=SERVICE_VERSION,
).set(1)

service_health_status.labels(
    service=SERVICE_NAME,
).set(1)


@app.get("/health")
def health() -> dict:
    service_health_status.labels(service=SERVICE_NAME).set(2)

    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "timestamp": datetime.now().isoformat(),  # noqa: DTZ005
    }


@app.get("/api/order")
def create_order(item_id: int = 1) -> dict:
    return {
        "service": SERVICE_NAME,
        "api": "/api/order",
        "order_id": str(uuid4()),
        "item_id": item_id,
        "order_status": "success",
        "message": "order created",
        "timestamp": datetime.now().isoformat(),  # noqa: DTZ005
    }


@app.get("/metrics")
def metrics() -> Response:
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,  # CONTENT_TYPE_LATEST 是一个常量，它的值就是 "text/plain; version=0.0.4; charset=utf-8"
    )
