# Week 05: 微服务与可观测性基础

## 本周目标

从单个 FastAPI 服务扩展到 `service_a -> service_b` 调用链，实践健康检查、中间件计时、跨服务 Trace ID、故障注入、结构化日志和并发压测。

## 调用拓扑

```text
Load Test / Browser
        |
        v
Service A :8000  --HTTP-->  Service B :8001
  /api/order                 /api/inventory
```

## 每日内容

| 天数 | 目录/文件 | 重点 |
| --- | --- | --- |
| Day29 | `day29_aiops_concepts.md` | Metrics、Logs、Traces 与 Alert/Incident/RCA |
| Day30 | `day30_service_a.py` | FastAPI 路由、JSON、ASGI、中间件 |
| Day31 | `day31_service_a_and_b/` | HTTP 服务依赖、超时与级联失效 |
| Day32 | `day32_fault_injection/` | 环境变量控制延迟和 HTTP 500 |
| Day33 | `day33_structured_logging/` | 请求级日志和 Trace ID |
| Day34 | `day34_load_test/` | ThreadPoolExecutor 并发压测 |
| Day35 | `day35_README.md` | 周复盘与验收 |

## 验收方式

分别启动两个服务，再从第三个终端运行负载脚本。重点观察：HTTP 200 与业务失败的区别、Service B 延迟如何传导到 Service A、相同 Trace ID 如何串联上下游日志。

## 工程边界

Demo 使用同步 `requests` 展示阻塞与超时；生产环境还应考虑连接池、重试退避、熔断、限流、幂等和异步客户端。
