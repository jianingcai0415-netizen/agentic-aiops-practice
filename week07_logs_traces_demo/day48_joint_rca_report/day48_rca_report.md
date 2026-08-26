# Day 48 - Metrics + Logs + Traces 联合排查报告

## 1. 告警背景

本次演练模拟 Service B 变慢或报错，并观察它如何影响上游 Service A。

- 演练时间：`2026-08-19T09:01:37.110289+00:00`
- 演练模式：`slow`
- 请求地址：`http://127.0.0.1:8000/api/order?simulate_b_slow=true`
- 客户端观测耗时：`1300.167 ms`
- HTTP 状态码：`200`
- trace_id：`3b5346638e12f28bae9cf9ee2c05811a`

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

- 命中的 trace_id：`3b5346638e12f28bae9cf9ee2c05811a`
- 涉及服务：`service_a, service_b`
- 日志事件数：`7`
- 错误日志数：`0`
- 关键事件：`downstream_call_completed, downstream_call_started, inventory_db_lookup_completed, inventory_db_lookup_started, inventory_request_received, order_completed, order_request_received`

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
| 2026-08-19T09:01:35.824789 | service_a | order_request_received | c6c309eee18997b5 | - | Service A received order request. |
| 2026-08-19T09:01:35.828684 | service_a | downstream_call_started | cd87a7664871c8ea | - | Service A starts calling Service B. |
| 2026-08-19T09:01:35.864167 | service_b | inventory_request_received | 5581167186920173 | - | Service B received inventory request. |
| 2026-08-19T09:01:35.865155 | service_b | inventory_db_lookup_started | 8b3cd297baafc2ae | - | Start checking inventory database. |
| 2026-08-19T09:01:37.066195 | service_b | inventory_db_lookup_completed | 8b3cd297baafc2ae | 200 | Inventory database lookup completed. |
| 2026-08-19T09:01:37.073231 | service_a | downstream_call_completed | cd87a7664871c8ea | 200 | Service A completed calling Service B. |
| 2026-08-19T09:01:37.074229 | service_a | order_completed | c6c309eee18997b5 | 200 | Order completed successfully. |

错误日志原始片段：

```json
[]
```

## 5. RCA 结论

根因倾向于 Service B 的库存查询变慢，导致 Service A 等待下游响应时间变长。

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
  "order_status": "success",
  "inventory_check": {
    "service": "service_b",
    "api": "/api/inventory",
    "item_id": 1,
    "stock_remaining": 82,
    "status": "sufficient"
  },
  "trace_id": "3b5346638e12f28bae9cf9ee2c05811a",
  "span_id": "c6c309eee18997b5"
}
```
