# Day 47 - Trace 与 Log 关联复盘

## 1. 本日定位

Day47 的目标是把 Day46 的 OpenTelemetry Trace 和 Day43 的 JSON 结构化日志关联起来。

核心闭环：

```text
OpenTelemetry 生成 trace_id / span_id
-> FastAPI 和 requests 自动创建 Span
-> JSON 日志自动写入当前 trace_id / span_id
-> 用 trace_id 精确查出一次请求的所有日志
```

这一步是 Agentic AIOps 做 RCA 的关键基础：Trace 告诉 Agent “调用链哪里慢”，Log 告诉 Agent “具体为什么错”。

## 2. 当前文件职责

`otel_logging.py`

- 初始化 OpenTelemetry Trace。
- 使用 `ConsoleSpanExporter` 把 Span 打印到终端。
- 配置 JSONL 日志文件。
- 写日志时自动注入当前 Span 的 `trace_id` 和 `span_id`。

`day47_service_a.py`

- Service A 的订单服务。
- 使用 `FastAPIInstrumentor` 自动追踪入站请求。
- 使用 `RequestsInstrumentor` 自动追踪对 Service B 的 HTTP 调用。
- 在 requests hook 中记录 `downstream_call_started` 和 `downstream_call_completed`。

`day47_service_b.py`

- Service B 的库存服务。
- 使用 `FastAPIInstrumentor` 自动追踪入站请求。
- 手动创建 `inventory_db_lookup` Span，模拟数据库查询。
- 支持 `simulate_slow` 和 `simulate_error`。

`trace_log_query.py`

- 根据 `trace_id` 查询 `logs/*.jsonl`。
- 用于验证同一次请求的 A/B 日志是否能被串联。

## 3. 启动命令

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

## 4. 正常请求验证

终端 3：发起一次订单请求。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day47_trace_log_correlation

$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing
$body = $response.Content | ConvertFrom-Json
$traceId = $body.trace_id
$traceId
```

用 `trace_id` 查询日志：

```powershell
..\..\.venv\Scripts\python.exe .\trace_log_query.py --trace-id $traceId
```

预期看到：

```text
service_a order_request_received
service_a downstream_call_started
service_b inventory_request_received
service_b inventory_db_lookup_started
service_b inventory_db_lookup_completed
service_a downstream_call_completed
service_a order_completed
```

同时观察 Service A / Service B 终端，应能看到 OpenTelemetry 打印出的 Span。

## 5. 慢调用验证

```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_slow=true" -UseBasicParsing
$body = $response.Content | ConvertFrom-Json
$traceId = $body.trace_id
$traceId

..\..\.venv\Scripts\python.exe .\trace_log_query.py --trace-id $traceId
```

重点观察：

- Service B 的 `inventory_db_lookup` Span 耗时明显变长。
- Service A 的 HTTP client Span 也会变长。
- 同一个 `trace_id` 下的日志能证明慢调用发生在下游库存查询阶段。

## 6. 下游错误验证

```powershell
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_error=true" -UseBasicParsing
    $body = $response.Content | ConvertFrom-Json
} catch {
    $body = $_.ErrorDetails.Message | ConvertFrom-Json
}

$traceId = $body.trace_id
$traceId

..\..\.venv\Scripts\python.exe .\trace_log_query.py --trace-id $traceId
```

预期看到：

```text
service_a order_request_received
service_a downstream_call_started
service_b inventory_request_received
service_b inventory_db_lookup_started
service_b inventory_db_lookup_failed
service_a downstream_call_completed
service_a order_failed
```

其中：

- `inventory_db_lookup_failed` 是 Service B 的根因日志。
- `order_failed` 是 Service A 感知到下游失败后的结果日志。
- 两者拥有同一个 `trace_id`，说明链路和日志已经关联。

## 7. Trace 和 Log 分别解决什么

Trace 解决：

```text
谁调用谁？
哪个 Span 最慢？
错误沿着哪条链路传播？
```

Log 解决：

```text
具体报错是什么？
业务参数是什么？
某个阶段发生了什么事件？
```

Trace-Log Correlation 解决：

```text
先用 Trace 定位慢 Span，再用 trace_id / span_id 查对应日志。
```

## 8. Day46 和 Day47 的区别

| 对比项 | Day46 OpenTelemetry Basics | Day47 Trace Log Correlation |
| --- | --- | --- |
| 核心目标 | 看懂 Trace / Span | 把 Trace 和 Log 关联 |
| 主要输出 | 终端 Span | Span + JSONL 日志 |
| 查询方式 | 人眼看终端 Span | `trace_log_query.py --trace-id` |
| RCA 价值 | 知道哪里慢 | 知道哪里慢以及为什么错 |

## 9. 一次请求的链路图

```mermaid
sequenceDiagram
    participant User
    participant A as Service A /api/order
    participant B as Service B /api/inventory
    participant DB as inventory_db_lookup

    User->>A: GET /api/order
    Note over A: SERVER Span<br/>log: order_request_received
    A->>B: requests.get /api/inventory
    Note over A,B: CLIENT Span<br/>traceparent 自动透传
    Note over B: SERVER Span<br/>log: inventory_request_received
    B->>DB: mock database lookup
    Note over DB: INTERNAL Span<br/>log: inventory_db_lookup_started/completed
    DB-->>B: stock result
    B-->>A: inventory JSON
    A-->>User: order success
```

## 10. 面试表达

> Day47 我把 Trace 和 Log 做了关联。OpenTelemetry 负责生成标准的 trace_id、span_id 和父子 Span 关系；结构化日志在写入时从当前上下文读取 trace_id 和 span_id，并写入 JSONL。这样当 Prometheus 或 Grafana 发现 Service A 延迟异常时，Agent 可以先沿 Trace 找到耗时最长的 Span，再用同一个 trace_id 精确检索日志，最终把“哪里慢”和“为什么错”关联起来。这就是 Agentic AIOps 做 RCA 的关键基础。

## 11. 本日验收

完成下面几项即可：

```text
1. Service A 和 Service B 都能启动。
2. /api/order 能调用 /api/inventory。
3. 终端能看到 OpenTelemetry Span。
4. logs/service_a.jsonl 和 logs/service_b.jsonl 都生成 JSON 日志。
5. 同一次请求的 A/B 日志拥有相同 trace_id。
6. 每条关键日志都带 trace_id 和 span_id。
7. 能用 trace_log_query.py --trace-id xxx 查出完整链路日志。
```
