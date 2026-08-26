# Week 07 - Logs / Traces / OpenTelemetry 可观测性 Demo

## 1. 项目定位

本 Demo 面向 Agentic AIOps 实习场景，目标是打通微服务中的 Metrics、Logs、Traces 三类可观测性数据。

核心能力：

- Service A 调用 Service B，模拟真实微服务依赖。
- 使用结构化 JSON 日志记录请求、错误、trace_id、span_id。
- 使用 OpenTelemetry 生成 Trace / Span，串联跨服务调用链。
- 使用日志查询和聚合工具，从告警追到具体服务和错误日志。
- 最终生成 Metrics + Logs + Traces 联合 RCA 报告。

一句话总结：

> Metrics 发现异常，Traces 定位异常服务，Logs 解释异常原因。

## 2. 三大支柱关系

| 数据 | 作用 | 回答的问题 | 本项目对应内容 |
| --- | --- | --- | --- |
| Metrics | 宏观报警器 | 系统是不是出事了？ | Prometheus / Grafana / PromQL / Alert |
| Traces | 空间导航仪 | 问题发生在哪个服务链路？ | OpenTelemetry trace_id / span_id |
| Logs | 微观显微镜 | 具体因为什么失败？ | JSONL 结构化日志与错误信息 |

排障时不要单独依赖任何一种数据：

- 只看 Metrics：知道慢了，但不知道谁导致的。
- 只看 Logs：语义丰富，但噪声巨大。
- 只看 Traces：知道链路位置，但缺少具体业务错误。
- 三者联合：时间、空间、语义同时收敛，降低误判。

## 3. 微服务拓扑

```mermaid
flowchart LR
    Client["Client / Browser / Load Test"] --> A["Service A: /api/order"]
    A --> B["Service B: /api/inventory"]
    A --> LA["service_a.jsonl"]
    B --> LB["service_b.jsonl"]
    A --> T["OpenTelemetry Trace"]
    B --> T
```

调用链：

```text
[Client]
   |
   v
[Service A: GET /api/order]
   |
   v
[Service B: GET /api/inventory]
```

## 4. 启动命令

终端 1：启动 Service B。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day47_trace_log_correlation
..\..\.venv\Scripts\python.exe -m uvicorn day47_service_b:app --reload --port 8001
```

终端 2：启动 Service A。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day47_trace_log_correlation
..\..\.venv\Scripts\python.exe -m uvicorn day47_service_a:app --reload --port 8000
```

浏览器验证：

```text
http://127.0.0.1:8000/api/order
```

慢调用验证：

```text
http://127.0.0.1:8000/api/order?simulate_b_slow=true
```

错误调用验证：

```text
http://127.0.0.1:8000/api/order?simulate_b_error=true
```

## 5. PromQL 查询原语

Service A 的 5xx 错误率：

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[1m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[1m]))
```

Service A 的 P95 延迟：

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[1m])
  )
)
```

按接口统计 QPS：

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total[1m])
)
```

核心理解：

- `rate()`：把 Counter 总量转成每秒速率。
- `sum()`：聚合多个实例或标签维度。
- `histogram_quantile()`：从 Histogram 桶中估算 P95 / P99 延迟。

## 6. 结构化日志样例

```json
{
  "timestamp": "2026-08-19T10:05:01.123456+00:00",
  "level": "ERROR",
  "service": "service_b",
  "event": "inventory_db_lookup_failed",
  "message": "Inventory database timeout.",
  "endpoint": "/api/inventory",
  "status_code": 500,
  "error_type": "RuntimeError",
  "error_message": "Inventory database timeout.",
  "trace_id": "4f2a9f6e2a8d4ad8a7e7b56c8d1c9a11",
  "span_id": "9c12ab34ef567890"
}
```

为什么重要：

- `trace_id`：跨服务串联一次完整请求。
- `span_id`：定位当前动作切片。
- `service`：定位故障服务。
- `event`：定位业务事件。
- `error_type/error_message`：提供 RCA 语义证据。

## 7. 日志查询命令

按错误级别查询：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day44_log_query_tool
..\..\.venv\Scripts\python.exe .\log_query.py --level ERROR
```

按服务查询：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --service service_b
```

按 trace_id 查询完整链路日志：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --trace-id 你的trace_id
```

查看 Top N 高频错误：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day45_log_error_aggregation
..\..\.venv\Scripts\python.exe .\error_topn.py --top 5
```

生成 Day48 RCA 报告：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day48_joint_rca_report
..\..\.venv\Scripts\python.exe .\collect_rca_evidence.py --mode slow
```

## 8. Agentic RCA 标准流程

```text
Prometheus Alert
   |
   v
Metrics: 发现 service_a P95 延迟或 5xx 错误率异常
   |
   v
Trace: 根据异常请求的 trace_id 查看 A -> B 调用链
   |
   v
Logs: 用 trace_id 精确查询 service_a / service_b 日志
   |
   v
RCA: 判断根因服务、错误类型、影响范围和修复建议
```

具体步骤：

1. Prometheus 触发 Firing 告警。
2. 先看 Metrics，确认异常时间窗口和异常指标。
3. 再看 Trace，判断慢在 Service A 自身还是下游 Service B。
4. 提取 trace_id，查询同一次请求的结构化日志。
5. 若日志中出现 `inventory_db_lookup_failed`，根因倾向 Service B。
6. 输出 RCA 报告，不盲目重启 Service A。

## 9. 排障判断模板

Service B 变慢：

```text
现象：Service A 的 /api/order P95 延迟升高。
Trace：A 的主要耗时集中在等待 B 的 /api/inventory。
Logs：Service B 有库存查询开始与完成日志，但耗时明显升高。
结论：Service A 是受害者，根因倾向 Service B 查询慢。
```

Service B 报错：

```text
现象：Service A 出现 502 或错误率升高。
Trace：A 调 B 的客户端 Span 返回异常。
Logs：Service B 出现 inventory_db_lookup_failed，status_code=500。
结论：根因倾向 Service B 库存数据库超时或连接失败。
```

## 10. 为什么多源数据能降低误判

Metrics 限定时间：

> 告诉 Agent 哪一分钟开始异常，避免全量乱查。

Trace 限定空间：

> 告诉 Agent 哪条调用链、哪个服务节点最可疑。

Logs 提供语义：

> 告诉 Agent 是数据库超时、连接失败，还是业务参数错误。

三者联合后，Agent 不再凭单一现象猜测，而是基于证据链推理。

## 11. 三分钟面试说法

Metrics、Traces 和 Logs 构成了现代 AIOps 的核心数据底座。Metrics 是宏观报警器，负责告诉我们系统是不是出事了，比如 QPS 下降、错误率升高或 P95 延迟超标；Traces 是空间导航仪，负责告诉我们请求经过了哪些微服务，以及耗时集中在哪个节点；Logs 是微观显微镜，负责给出最终的业务语义证据，比如数据库超时、连接失败或异常堆栈。

在我的 Demo 中，Service A 的 `/api/order` 会调用 Service B 的 `/api/inventory`。当 Service B 变慢或返回 500 时，入口侧的 Service A 会出现延迟或错误。排障时我不会直接认定 A 是根因，而是先通过 Metrics 发现告警时间窗口，再通过 OpenTelemetry Trace 查看 A -> B 调用链，最后用同一个 trace_id 查询结构化 JSON 日志，定位到 Service B 的具体错误事件。

这套流程的核心价值是降低误判。Metrics 限定时间，Trace 限定空间，Logs 提供语义证据。三者合在一起，可以把大模型 Agent 的假设空间大幅压缩，避免它在海量日志中产生幻觉式 RCA，也为后续自动化自愈提供可靠依据。