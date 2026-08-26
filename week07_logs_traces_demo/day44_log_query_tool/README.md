# Day 44 - 日志查询工具速查

## 1. 本日目标

第 44 天把第 43 天生成的 JSONL 结构化日志变成可查询的证据库。

核心验收：

- 能按 `service`、`level`、`event`、`keyword` 过滤日志。
- 能按 `start_time` / `end_time` 裁剪时间窗口。
- 能通过 `trace_id` 查出同一次请求在 Service A 和 Service B 中的所有日志。

## 2. 前置条件

先确保第 43 天已经产生日志：

```text
week07_logs_traces_demo/day43_structured_logging/logs/service_a.jsonl
week07_logs_traces_demo/day43_structured_logging/logs/service_b.jsonl
```

进入第 44 天目录：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day44_log_query_tool
```

查看脚本参数：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --help
```

## 3. 常用查询命令

查询默认日志目录中的前 20 条：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py
```

按服务过滤：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --service service_a
```

按级别过滤：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --level ERROR
```

按事件过滤：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --event downstream_call_failed
```

按关键字全文搜索：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --keyword inventory
```

组合查询：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --service service_a --level ERROR
```

输出完整 JSON：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --service service_a --format json
```

取消条数限制：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --level ERROR --limit 0
```

## 4. 按 trace_id 还原调用链

先到第 43 天目录发一次请求并取出 `trace_id`：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging

$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing
$body = $response.Content | ConvertFrom-Json
$traceId = $body.trace_id
$traceId
```

回到第 44 天目录查询这条链路：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day44_log_query_tool

..\..\.venv\Scripts\python.exe .\log_query.py --trace-id $traceId
```

预期能看到：

- Service A 的 `/api/order` 请求日志。
- Service A 的 `downstream_call_started` / `downstream_call_completed`。
- Service B 的 `/api/inventory` 请求日志。
- 这些日志拥有同一个 `trace_id`。

## 5. 时间范围查询

先查看日志中的时间格式：

```powershell
Get-Content ..\day43_structured_logging\logs\service_a.jsonl -Tail 1
```

按时间窗口查询：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py `
  --start-time "2026-08-15T10:00:00+00:00" `
  --end-time "2026-08-15T10:10:00+00:00"
```

注意：

- 第 43 天日志使用 UTC 时间。
- 如果时间字符串没有时区，脚本会默认按 UTC 处理。

## 6. 故障排查示例

制造下游报错：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging

try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_error=true" -UseBasicParsing
    $response.Content
} catch {
    $_.Exception.Response.StatusCode.value__
}
```

查询错误日志：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day44_log_query_tool

..\..\.venv\Scripts\python.exe .\log_query.py --level ERROR
```

查询下游调用失败事件：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --event downstream_call_failed
```

拿到错误日志中的 `trace_id` 后继续下钻：

```powershell
..\..\.venv\Scripts\python.exe .\log_query.py --trace-id "替换成真实trace_id"
```

排查逻辑：

```text
先查 ERROR
-> 提取 trace_id
-> 用 trace_id 查询完整链路
-> 判断是 Service A 自身失败，还是 Service B 下游失败
```

## 7. 核心代码思路

最重要的函数是：

```python
query_logs(
    log_dir,
    service=None,
    level=None,
    event=None,
    trace_id=None,
    request_id=None,
    keyword=None,
    start_time=None,
    end_time=None,
    limit=20,
)
```

过滤顺序：

```text
读取 *.jsonl
-> json.loads(line)
-> 按 service / level / event 精确匹配
-> 按 trace_id / request_id 精确匹配
-> 按 start_time / end_time 过滤时间窗口
-> 按 keyword 做全文兜底搜索
-> 按 timestamp 排序输出
```

## 8. Agent Tool 视角

第 44 天的 `log_query.py` 未来可以包装成 Agent 工具：

```python
def query_logs_tool(
    service: str | None = None,
    level: str | None = None,
    trace_id: str | None = None,
    keyword: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> list[dict]:
    ...
```

Agentic AIOps 工作流：

```text
Prometheus 告警触发
-> Agent 查询 service_a 的 ERROR 日志
-> Agent 提取 trace_id
-> Agent 查询同一 trace_id 的完整 A/B 日志
-> Agent 生成 RCA 结论
```

面试表达：

> 日志查询工具是 Agent 的外部感知能力。LLM 本身不能直接读取服务器日志，所以需要通过 Tool Calling 调用查询函数，把结构化日志作为上下文返回给模型。模型再基于 `trace_id`、`service`、`level` 和时间窗口还原故障链路。
