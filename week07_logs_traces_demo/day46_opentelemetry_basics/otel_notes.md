# Day 46 - OpenTelemetry 概念复盘

## 1. 本日定位

Day43 到 Day45 解决的是 Logs：

```text
结构化日志
-> 按条件查询
-> 高频错误聚合
```

Day46 开始补齐 Traces。它的目标不是继续查日志，而是解释一次请求在微服务之间到底经过了哪些动作。

本日代码用 `ConsoleSpanExporter` 把 Span 直接打印到终端，方便学习 Trace、Span 和 Context Propagation。

## 2. 核心概念

Trace：

```text
一次请求的完整生命周期。
```

例如一次 `/api/order` 请求从 Service A 到 Service B，它们应该共享同一个 `trace_id`。

Span：

```text
Trace 里的一个动作切片。
```

一次 HTTP 服务端处理、一次下游 HTTP 调用、一次数据库查询，都可以是 Span。

Context Propagation：

```text
跨服务传递 trace 上下文。
```

Service A 调用 Service B 时，通过 `inject(headers)` 把当前上下文写入 HTTP Header。Service B 收到请求后，通过 `extract(request.headers)` 读取上下文。

## 3. 当前文件职责

`otel_common.py`

- 初始化 `TracerProvider`
- 设置 `ConsoleSpanExporter`
- 设置 W3C Trace Context 传播器
- 提供 `trace_ids()` 读取当前 `trace_id` / `span_id`

`day46_service_a.py`

- 创建根 Span：`service_a HTTP GET /api/order`
- 创建客户端 Span：`service_a HTTP CLIENT -> service_b /api/inventory`
- 用 `inject(headers)` 把 trace 上下文传给 B

`day46_service_b.py`

- 从请求 Header 中 `extract` 上下文
- 创建服务端 Span：`service_b HTTP GET /api/inventory`
- 模拟慢调用或 500 错误

## 4. 运行命令

终端 1：启动 Service B。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day46_opentelemetry_basics
..\..\.venv\Scripts\python.exe -m uvicorn day46_service_b:app --reload --port 8001
```

终端 2：启动 Service A。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day46_opentelemetry_basics
..\..\.venv\Scripts\python.exe -m uvicorn day46_service_a:app --reload --port 8000
```

终端 3：发正常请求。

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing |
    Select-Object -ExpandProperty Content
```

模拟 B 变慢：

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_slow=true" -UseBasicParsing |
    Select-Object -ExpandProperty Content
```

模拟 B 报错：

```powershell
try {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_error=true" -UseBasicParsing |
        Select-Object -ExpandProperty Content
} catch {
    $_.Exception.Response.StatusCode.value__
}
```

## 5. 一次请求的 Span 结构

一次正常 `/api/order` 请求应包含 3 个核心 Span：

```text
Span 1: service_a HTTP GET /api/order
Span 2: service_a HTTP CLIENT -> service_b /api/inventory
Span 3: service_b HTTP GET /api/inventory
```

父子关系：

```text
Span 1 是根 Span，没有 parent_id
Span 2 的 parent_id = Span 1 的 span_id
Span 3 的 parent_id = Span 2 的 span_id
```

这说明：

```text
用户请求 A
-> A 创建服务端 Span
-> A 调 B 前创建客户端 Span
-> A 把 traceparent 注入 Header
-> B 从 Header 提取上下文
-> B 创建服务端 Span，并挂到 A 的客户端 Span 下面
```

## 6. 终端里重点看什么

Span 打印出来后重点看：

```text
name
context.trace_id
context.span_id
parent_id
kind
status
attributes
events
```

判断链路是否串起来：

- A 和 B 的 Span 应该有相同的 `trace_id`。
- B 的 `parent_id` 应该指向 A 的 client span。
- 慢调用时，B 的 Span 耗时会明显变长。
- 报错时，Span 的 `status` 应该是 ERROR，并能看到 exception 事件。

## 7. Day43 和 Day46 的区别

| 对比项 | Day43 结构化日志 | Day46 OpenTelemetry |
| --- | --- | --- |
| 核心数据 | JSONL 日志 | Trace / Span |
| 关联字段 | 手动传 `X-Trace-Id` | 标准 `traceparent` |
| 重点 | 能按 trace_id 查日志 | 能用 span_id / parent_id 还原调用树 |
| 适合回答 | 发生了什么错误 | 谁调用谁，哪里耗时最长 |

Day43 的 trace_id 更像手写标记。

Day46 的 Trace 是标准化链路结构，可以表达父子调用关系和关键路径。

## 8. Trace 如何帮助 RCA

如果 Prometheus 告警显示 Service A 的 P95 延迟升高，只看 Metrics 无法判断：

```text
是 A 自己慢？
还是 A 等 B 太久？
还是 B 内部慢？
```

Trace 能拆出耗时：

```text
Service A 总耗时 = 5.0s
A 等待 B 耗时 = 4.9s
Service B 处理耗时 = 4.8s
```

结论：

```text
Service A 是受害者，Service B 更可能是根因。
```

## 9. 面试表达

> Metrics 能告诉我们 Service A 延迟升高，但不能告诉我们延迟来自哪里。Trace 会把一次请求拆成多个 Span，并通过 parent_id 还原调用树。Agent 可以沿着耗时最长的关键路径下钻：如果 A 的总耗时几乎都花在等待 B 上，而 B 的 Span 本身也很慢，那么根因更可能在下游 Service B。OpenTelemetry 的价值就在于用标准化 Trace Context 把跨进程调用串起来，为 RCA 提供拓扑和耗时证据。

## 10. 本日验收

完成下面几件事即可：

```text
1. 能解释 Trace、Span、Context Propagation。
2. 能启动 Service A 和 Service B。
3. 发起 /api/order 后，两个终端都能看到 Span 输出。
4. 能说明一次请求经过了哪 3 个 Span。
5. 能根据 parent_id 判断 A -> B 的调用关系。
6. 能解释 Trace 为什么能定位下游服务问题。
```
