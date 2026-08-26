# Day 48 - Metrics + Logs + Traces 联合排查报告

## 1. 告警背景

本次演练模拟 Service B 变慢或报错，并观察它如何影响上游 Service A。

- 演练时间：`2026-08-19T09:02:17.016337+00:00`
- 演练模式：`error`
- 请求地址：`http://127.0.0.1:8000/api/order?simulate_b_error=true`
- 客户端观测耗时：`26.244 ms`
- HTTP 状态码：`502`
- trace_id：`a1d28b577c8e60651829e7e288781403`

## 2. Metrics 证据

Metrics 负责回答：什么时候出问题，什么指标异常。第 39-41 天已经完成 PromQL、Grafana 和告警规则，本报告把它们作为排障入口。

P95 延迟查询：

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[1m])
  )
)
```

5xx 错误率查询：

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[1m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[1m]))
```

排障含义：如果 Service A 的 P95 延迟或 5xx 错误率升高，说明用户入口已经受影响，但 Metrics 还不能单独证明根因在哪个服务。

## 3. Trace 证据

Trace 负责回答：问题发生在哪个调用环节。

- 命中的 trace_id：`a1d28b577c8e60651829e7e288781403`
- 涉及服务：`service_a, service_b`
- 日志事件数：`7`
- 错误日志数：`3`
- 关键事件：`downstream_call_completed, downstream_call_started, inventory_db_lookup_failed, inventory_db_lookup_started, inventory_request_received, order_failed, order_request_received`

本地调用链：

```text
[Client]
   |
   v
[Service A: GET /api/order]
   |
   v
[Service B: GET /api/inventory]
```

## 4. Logs 证据

Logs 负责回答：具体为什么失败或变慢。这里按 trace_id 精确查询，避免被其他并发请求的日志干扰。

| time | service | event | span_id | status | message |
| --- | --- | --- | --- | --- | --- |
| 2026-08-19T09:02:16.965272 | service_a | order_request_received | 8daae2a4043575d4 | - | Service A received order request. |
| 2026-08-19T09:02:16.966254 | service_a | downstream_call_started | ce4af49d7452468a | - | Service A starts calling Service B. |
| 2026-08-19T09:02:16.969269 | service_b | inventory_request_received | d504eb1c2bf024b5 | - | Service B received inventory request. |
| 2026-08-19T09:02:16.970252 | service_b | inventory_db_lookup_started | b4817898ec821509 | - | Start checking inventory database. |
| 2026-08-19T09:02:16.970252 | service_b | inventory_db_lookup_failed | b4817898ec821509 | 500 | Inventory database timeout. |
| 2026-08-19T09:02:16.979320 | service_a | downstream_call_completed | ce4af49d7452468a | 500 | Service A completed calling Service B. |
| 2026-08-19T09:02:16.979320 | service_a | order_failed | 8daae2a4043575d4 | 502 | Order failed because downstream Service B failed. |

错误日志原始片段：

```json
[
  {
    "timestamp": "2026-08-19T09:02:16.970252+00:00",
    "level": "ERROR",
    "service": "service_b",
    "event": "inventory_db_lookup_failed",
    "message": "Inventory database timeout.",
    "trace_id": "a1d28b577c8e60651829e7e288781403",
    "span_id": "b4817898ec821509",
    "endpoint": "/api/inventory",
    "status_code": 500,
    "error_type": "RuntimeError",
    "error_message": "Inventory database timeout.",
    "_log_file": "service_b.jsonl",
    "_line_number": 15
  },
  {
    "timestamp": "2026-08-19T09:02:16.979320+00:00",
    "level": "ERROR",
    "service": "service_a",
    "event": "downstream_call_completed",
    "message": "Service A completed calling Service B.",
    "trace_id": "a1d28b577c8e60651829e7e288781403",
    "span_id": "ce4af49d7452468a",
    "source_service": "service_a",
    "source_endpoint": "/api/order",
    "target_service": "service_b",
    "target_endpoint": "/api/inventory",
    "http_method": "GET",
    "http_url": "http://127.0.0.1:8001/api/inventory?item_id=1&simulate_slow=False&simulate_error=True",
    "status_code": 500,
    "_log_file": "service_a.jsonl",
    "_line_number": 19
  },
  {
    "timestamp": "2026-08-19T09:02:16.979320+00:00",
    "level": "ERROR",
    "service": "service_a",
    "event": "order_failed",
    "message": "Order failed because downstream Service B failed.",
    "trace_id": "a1d28b577c8e60651829e7e288781403",
    "span_id": "8daae2a4043575d4",
    "endpoint": "/api/order",
    "status_code": 502,
    "error_type": "HTTPError",
    "error_message": "500 Server Error: Internal Server Error for url: http://127.0.0.1:8001/api/inventory?item_id=1&simulate_slow=False&simulate_error=True",
    "source_service": "service_a",
    "target_service": "service_b",
    "_log_file": "service_a.jsonl",
    "_line_number": 20
  }
]
```

## 5. RCA 结论

根因倾向于 Service B 的库存数据库查询失败，Service A 是上游受影响服务。

## 6. 处置建议

- 如果是 `slow` 模式：优先检查 Service B 的库存查询、数据库慢查询和连接池等待。
- 如果是 `error` 模式：优先检查 Service B 的库存数据库连接、超时配置和异常处理。
- Service A 不应盲目重启。A 的失败往往是下游 B 造成的级联影响。
- 对 Agentic AIOps 来说，下一步可以把 trace_id 作为主键继续调用日志查询工具和 Top N 聚合工具。

## 7. 为什么三类证据能降低误判

Metrics 把问题限定在告警时间窗口，Trace 把问题限定在调用链节点，Logs 给出具体错误语义。三者联合后，Agent 的假设空间会从“所有服务都可能有问题”收缩到“某个 trace_id 下的某个下游 Span 和日志事件”，从而降低误报和幻觉式 RCA。

## 8. 原始响应

```json
{
  "service": "service_a",
  "api": "/api/order",
  "order_status": "failed",
  "reason": "Inventory service unavailable: 500 Server Error: Internal Server Error for url: http://127.0.0.1:8001/api/inventory?item_id=1&simulate_slow=False&simulate_error=True",
  "trace_id": "a1d28b577c8e60651829e7e288781403",
  "span_id": "8daae2a4043575d4"
}
```
