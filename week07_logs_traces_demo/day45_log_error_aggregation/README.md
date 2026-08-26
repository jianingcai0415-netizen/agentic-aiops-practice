# Day 45 - 错误日志聚合复盘

## 1. 本日定位

Day45 接在 Day44 后面。

Day44 的 `log_query.py` 用来查日志明细：

```text
给定 service / level / trace_id / keyword，查出具体日志行。
```

Day45 的 `error_topn.py` 用来做错误聚合：

```text
从大量 ERROR 日志中提取错误签名，统计 Top N 高频错误。
```

排障顺序通常是：

```text
Prometheus 告警
-> Day45 先看 Top N 高频错误
-> 拿 example_trace_id
-> Day44 用 trace_id 查完整链路
-> 结合 Metrics / Logs / Traces 写 RCA
```

## 2. 核心验收

运行后要能输出：

- 错误类型：`error_signature`
- 出现次数：`count`
- 最近出现时间：`last_seen`
- 样例链路：`example_trace_id`

这些字段可以把日志风暴压缩成适合人和 Agent 阅读的摘要。

## 3. 常用命令

进入目录：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day45_log_error_aggregation
```

查看参数：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --help
```

查看 Top 5 错误：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py
```

查看 Top 3：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --top 3
```

只聚合 Service A：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --service service_a
```

只看最近 10 分钟：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --since-minutes 10
```

按关键字过滤：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --keyword inventory
```

输出 JSON，方便后续交给 Agent：

```powershell
..\..\.venv\Scripts\python.exe .\error_topn.py --format json
```

## 4. 制造测试错误

保持 Day43 的 Service A 和 Service B 正在运行。

进入 Day43 目录：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day43_structured_logging
```

制造几次下游 500：

```powershell
for ($i = 0; $i -lt 5; $i++) {
    try {
        Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_b_error=true" -UseBasicParsing | Out-Null
    } catch {
        Write-Host "expected error"
    }
}
```

再回到 Day45 查询：

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day45_log_error_aggregation
..\..\.venv\Scripts\python.exe .\error_topn.py --top 5
```

## 5. 核心代码思路

最关键的函数：

```python
extract_error_signature(record)
aggregate_errors(records)
```

处理流程：

```text
读取 *.jsonl
-> json.loads(line)
-> 筛选 ERROR 或 status_code >= 500
-> 提取 error_signature
-> 用 defaultdict 按 signature 分组
-> 统计 count
-> 更新 last_seen
-> 保存 example_trace_id
-> 按 count 倒序输出 Top N
```

`error_signature` 的意义：

```text
把同一种错误归为一类，避免 UUID、端口号、trace_id 等变量把同一种错误拆散。
```

## 6. 和 Day44 的区别

| 对比项 | Day44 log_query.py | Day45 error_topn.py |
| --- | --- | --- |
| 目标 | 查具体日志 | 聚合高频错误 |
| 输入 | service / level / trace_id / keyword | service / time window / keyword / top |
| 输出 | 原始日志明细 | 错误摘要 Top N |
| 使用时机 | 已经知道要查哪条链路 | 告警后先判断哪个错误最多 |
| Agent 角色 | 下钻工具 | 告警收敛工具 |

## 7. 面试表达

> 告警后不能把所有原始日志直接交给人或大模型，因为日志风暴会造成认知过载和上下文窗口溢出。我会先对 ERROR 日志做错误签名聚合，输出错误类型、出现次数和最近出现时间。Top N 高频错误通常代表主干故障源或最大爆炸半径，Agent 可以先分析最高频错误，再用 example_trace_id 调用日志查询工具还原完整链路。
