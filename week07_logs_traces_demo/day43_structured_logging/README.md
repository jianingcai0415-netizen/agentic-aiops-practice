# Day 43 - 结构化日志命令速查

## 1. 本日目标

第 43 天的目标是把普通文本日志升级为 JSON Lines 结构化日志。

核心验收点：

- `service_a.jsonl` 和 `service_b.jsonl` 是一行一个 JSON。
- 每行日志都能被程序解析成 Python `dict`。
- 日志包含 `timestamp`、`level`、`service`、`event`、`endpoint`、`status_code`、`duration_ms`、`request_id`、`trace_id`。
- 一次 `/api/order` 请求能够用同一个 `trace_id` 串联 Service A 和 Service B。

## 2. 进入目录

所有命令默认在第三个终端执行。Service A 和 Service B 的两个终端保持运行。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging
```

## 3. 启动两个服务

终端 1：启动 Service B。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging
..\..\.venv\Scripts\python.exe -m uvicorn day43_service_b:app --reload --port 8001
```

终端 2：启动 Service A。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging
..\..\.venv\Scripts\python.exe -m uvicorn day43_service_a:app --reload --port 8000
```

## 4. 验证服务存活

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing | Select-Object -ExpandProperty Content
```

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8001/health" -UseBasicParsing | Select-Object -ExpandProperty Content
```

预期：

- 8000 返回 `service_a`。
- 8001 返回 `service_b`。
- 返回中包含 `trace_id` 和 `request_id`。

## 5. 发送正常请求

```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing
$response.Content
```

预期：

- 外层响应来自 `service_a`。
- `inventory_check` 中包含 `service_b` 的库存结果。
- 外层 `trace_id` 和 `inventory_check.trace_id` 一致。

## 6. 查看日志文件

```powershell
Get-ChildItem .\logs
```

预期至少看到：

```text
service_a.jsonl
service_b.jsonl
```

查看 Service A 最近日志：

```powershell
Get-Content .\logs\service_a.jsonl -Tail 5
```

查看 Service B 最近日志：

```powershell
Get-Content .\logs\service_b.jsonl -Tail 5
```

## 7. 验证 JSON 日志能被解析

```powershell
..\..\.venv\Scripts\python.exe .\verify_json_log.py .\logs\service_a.jsonl
```

```powershell
..\..\.venv\Scripts\python.exe .\verify_json_log.py .\logs\service_b.jsonl
```

预期输出应包含：

```text
Parsed log lines: ...
First record is a Python dict:
<class 'dict'>
Available fields:
...
Example trace_id:
...
```

这一步证明日志不是普通字符串，而是可以被程序稳定解析的结构化数据。

## 8. PowerShell 按字段查看日志

查看 Service A 最新一条日志：

```powershell
Get-Content .\logs\service_a.jsonl -Tail 1 |
    ConvertFrom-Json |
    Select-Object timestamp, level, service, event, endpoint, status_code, duration_ms, trace_id, request_id
```

查看 Service B 最新一条日志：

```powershell
Get-Content .\logs\service_b.jsonl -Tail 1 |
    ConvertFrom-Json |
    Select-Object timestamp, level, service, event, endpoint, status_code, duration_ms, trace_id, request_id
```

## 9. 用 trace_id 串联 A/B 日志

先发起一次请求，并从响应中取出 `trace_id`：

```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing
$body = $response.Content | ConvertFrom-Json
$traceId = $body.trace_id
$traceId
```

查询 Service A 中同一个 `trace_id` 的日志：

```powershell
Get-Content .\logs\service_a.jsonl |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.trace_id -eq $traceId } |
    Select-Object timestamp, service, event, endpoint, status_code, duration_ms, source_service, source_endpoint, target_service, target_endpoint
```

查询 Service B 中同一个 `trace_id` 的日志：

```powershell
Get-Content .\logs\service_b.jsonl |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.trace_id -eq $traceId } |
    Select-Object timestamp, service, event, endpoint, status_code, duration_ms, trace_id, request_id
```

验收重点：

- A 的日志里能看到 `downstream_call_started`。
- A 的日志里能看到 `downstream_call_completed`。
- 下游调用日志包含 `source_service=service_a`、`source_endpoint=/api/order`、`target_service=service_b`、`target_endpoint=/api/inventory`。
- B 的日志里能看到同一个 `trace_id` 的 `/api/inventory` 请求。

## 10. 验证下游慢调用

```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_slow=true" -UseBasicParsing
$body = $response.Content | ConvertFrom-Json
$traceId = $body.trace_id
$traceId
```

查看这次 trace 在 A 中的耗时：

```powershell
Get-Content .\logs\service_a.jsonl |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.trace_id -eq $traceId } |
    Select-Object timestamp, service, event, status_code, duration_ms, target_service, target_endpoint
```

预期：

- `downstream_call_completed` 的 `duration_ms` 明显变大。
- `request_completed` 的 `duration_ms` 也会变大。

这证明下游 Service B 变慢会传导到上游 Service A。

## 11. 验证下游报错

```powershell
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_error=true" -UseBasicParsing
    $response.Content
} catch {
    $_.Exception.Response.StatusCode.value__
}
```

查看 Service A 最近错误日志：

```powershell
Get-Content .\logs\service_a.jsonl -Tail 20 |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.level -eq "ERROR" } |
    Select-Object timestamp, service, event, status_code, duration_ms, target_service, target_endpoint, error_type, error_message, trace_id
```

查看 Service B 最近错误日志：

```powershell
Get-Content .\logs\service_b.jsonl -Tail 20 |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.level -eq "ERROR" } |
    Select-Object timestamp, service, event, endpoint, status_code, duration_ms, error_type, error_message, trace_id
```

预期：

- Service B 记录 `status_code=500`。
- Service A 记录 `downstream_call_failed`。
- 两边可以用同一个 `trace_id` 串联。

## 12. request_id 和 trace_id 的区别

`request_id`：

- 标识某一个服务内部收到的一次 HTTP 请求。
- Service A 和 Service B 的 `request_id` 可以不同。

`trace_id`：

- 标识一次跨服务调用链。
- 同一次 `/api/order -> /api/inventory` 调用中，A 和 B 的 `trace_id` 应该一致。

面试表达：

> request_id 用于服务内排查，trace_id 用于跨服务链路追踪。结构化日志把这些字段固定下来，后续日志查询工具或 AIOps Agent 就可以直接按字段过滤，而不是依赖脆弱的正则表达式。

## 13. 第 43 天最终验收

完成下面三件事，就说明第 43 天过关：

```text
1. logs/service_a.jsonl 和 logs/service_b.jsonl 都是一行一个 JSON。
2. verify_json_log.py 能把日志解析成 dict。
3. 同一次 /api/order 请求，在 A 和 B 日志中拥有同一个 trace_id。
```
