import time
from datetime import datetime
from uuid import uuid4

# 从 uuid 模块中导入 uuid4 函数，用于生成一个全局唯一的随机 ID（UUID v4）
# uuid4() 生成的 ID 在全球范围内几乎不可能重复，因此非常适合作为 request_id（请求唯一标识）
from fastapi import FastAPI, Request

app = FastAPI(
    title="Service A - Order Service",
    version="0.1.0",
)


@app.middleware(
    "http"
)  # 把这个函数注册成一个全局 HTTP 中间件。所有进入服务的请求，无论路径是 /health、/metrics、/simulate，都会先进入这个函数，然后才会进入具体路由函数
async def record_request_latency(request: Request, call_next):
    # async def（异步函数):允许函数内部使用 await 关键字来主动让出 CPU 控制权，等 call_next 的结果准备好后，再回到这里继续执行
    # call_next（关键参数）:它的类型是一个可调用对象（Callable）,它是“请求管道中的下一个节点”,下一个中间件函数,必须在后面加上 await 来调用它
    """
    简化版请求耗时中间件。

    工业实践中，这里通常会把 duration 写入 Prometheus Histogram。
    例如：
    http_request_duration_seconds{method="GET", path="/api/order"}

    这里先用响应头和终端打印帮助理解中间件工作流。
    """

    start_time = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start_time
    duration_ms = round(duration * 1000, 2)

    response.headers["X-Process-Time-Ms"] = str(duration_ms)
    # response.headers代表了将要发回给客户端的 HTTP 响应头
    # X- 前缀是 IETF 约定，表示“自定义非标准头字段”，不会干扰浏览器或标准协议解析
    # HTTP 头只能传输字符串

    print(
        {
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
    """
    健康检查接口。

    在真实系统中，Kubernetes 或负载均衡器会定期请求这个接口。
    如果连续失败，说明服务可能不可用，需要重启或摘除流量。
    """

    return {
        "service": "service_a",
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/order")
def create_order() -> dict:
    # 在 FastAPI 中，def 函数会被放在外部线程池（ThreadPool）中执行，而 async def 函数会在主事件循环中执行
    """
    模拟下单接口。

    第 30 天只做单服务版本。
    第 31 天会让 service_a 调用 service_b 的库存接口。
    第 32 天会继续注入延迟和错误。
    """

    order_id = str(uuid4())

    return {
        "service": "service_a",
        "api": "/api/order",
        "order_id": order_id,
        "status": "success",
        "message": "order created",
        "timestamp": datetime.now().isoformat(sep=" "),
    }
