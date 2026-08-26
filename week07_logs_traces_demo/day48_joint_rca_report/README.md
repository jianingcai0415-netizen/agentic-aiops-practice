# Day 48 - Metrics + Logs + Traces 联合排查复盘

## 1. 今日目标

第 48 天的重点不是再单独学习一种工具，而是把前面几天搭好的可观测性能力串成一条完整排障链路。

本日目标：

- 用 Metrics 发现异常发生的时间和指标。
- 用 Trace 定位异常发生在哪个服务调用环节。
- 用 Logs 解释异常背后的具体原因。
- 将一次排障过程整理成 Markdown RCA 报告。

对应实习能力：

- 能讲清楚可观测性三大支柱如何协同。
- 能从告警出发，按证据链追到下游服务问题。
- 能把排障过程整理成 Agent 可消费的结构化上下文。

## 2. 三类证据分别回答什么

| 数据类型 | 回答的问题 | 本项目中的作用 |
| --- | --- | --- |
| Metrics | 什么时候出问题，什么指标异常 | Prometheus / Grafana 发现 P95 延迟、错误率、QPS 异常 |
| Traces | 问题出在哪个调用环节 | OpenTelemetry 通过 trace_id / span_id 串起 A -> B 调用链 |
| Logs | 具体为什么失败或变慢 | JSONL 日志记录业务事件、错误类型、错误信息、耗时上下文 |

核心记忆：

> Metrics 是报警器，Trace 是导航图，Logs 是定案证据。

## 3. 和前几天的关系

| 天数 | 产物 | Day48 中的用途 |
| --- | --- | --- |
| Day39 | PromQL 查询 | 用 rate、sum、histogram_quantile 分析请求率、错误率、P95 延迟 |
| Day41 | Prometheus 告警规则 | 把指标越线变成 Pending / Firing 告警 |
| Day43 | 结构化 JSON 日志 | 让日志可以按 service、level、trace_id 精确查询 |
| Day44 | 日志查询工具 | 根据 trace_id 找出一次请求的完整日志证据 |
| Day45 | Top N 错误聚合 | 告警后优先分析最高频错误，降低日志噪声 |
| Day47 | Trace + Log 关联 | 让每条日志都带 trace_id / span_id，完成跨服务证据串联 |
| Day48 | 联合 RCA 报告 | 把指标、链路、日志证据整理成一次完整排障记录 |

## 4. 本日文件

| 文件 | 作用 |
| --- | --- |
| `collect_rca_evidence.py` | 发起一次请求，按 trace_id 收集 Day47 日志，并生成 RCA Markdown 报告 |
| `day48_rca_report.md` | 默认输出报告，通常用于 slow 模式 |
| `day48_error_rca_report.md` | error 模式输出报告 |
| `day48_normal_baseline.md` | normal 模式输出报告，用作正常基线对照 |
| `README.md` | 当前复盘文档 |

## 5. 启动服务

所有命令都在 PowerShell 终端执行。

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

看到 `order_status`、`trace_id`、`inventory_check`，说明 A -> B 链路已打通。

## 6. 生成 RCA 报告

终端 3：进入 Day48 目录。

```powershell
cd C:\path\to\aiops-practice\week07_logs_traces_demo\day48_joint_rca_report
```

生成慢调用报告：

```powershell
..\..\.venv\Scripts\python.exe .\collect_rca_evidence.py --mode slow
```

生成 500 错误报告：

```powershell
..\..\.venv\Scripts\python.exe .\collect_rca_evidence.py --mode error --output .\day48_error_rca_report.md
```

生成正常基线报告：

```powershell
..\..\.venv\Scripts\python.exe .\collect_rca_evidence.py --mode normal --output .\day48_normal_baseline.md
```

查看脚本参数：

```powershell
..\..\.venv\Scripts\python.exe .\collect_rca_evidence.py --help
```

## 7. 三种模式怎么理解

| 模式 | 请求参数 | 预期现象 | 排障含义 |
| --- | --- | --- | --- |
| `normal` | 无故障参数 | A 调 B 成功，日志无明显 ERROR | 建立正常基线 |
| `slow` | `simulate_b_slow=true` | B 内部查询 sleep，A 的整体耗时升高 | A 慢不一定是 A 的根因，可能是下游 B 拖慢 |
| `error` | `simulate_b_error=true` | B 返回 500，A 返回 502 | B 是故障源，A 是上游受害者 |

关键理解：

- A 的接口变慢，不代表 A 自己有问题。
- A 的 502 往往是下游 B 的 500 级联造成的。
- trace_id 是把 A、B 日志重新串成一条证据链的主键。

## 8. Metrics 查询要点

P95 延迟：

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[1m])
  )
)
```

5xx 错误率：

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[1m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[1m]))
```

注意：

- Metrics 只能告诉你 Service A 的入口指标异常。
- Metrics 不能单独证明根因在 A 还是 B。
- 所以指标告警后，必须继续看 Trace 和 Logs。

## 9. Trace 排障要点

一次标准请求链路：

```text
[Client]
   |
   v
[Service A: GET /api/order]
   |
   v
[Service B: GET /api/inventory]
```

排查顺序：

1. 先从告警时间窗口找高延迟或错误请求。
2. 提取请求对应的 `trace_id`。
3. 查看这个 trace_id 下有哪些 Span。
4. 找耗时最长或状态为 ERROR 的 Span。
5. 判断问题是上游处理慢，还是下游依赖慢。

面试表达：

> Trace 的价值是把“谁慢”转化成“慢在调用链哪一段”。在微服务里，入口服务告警可能只是级联结果，Trace 能帮助 Agent 沿着关键路径下钻到真实故障节点。

## 10. Logs 排障要点

Day47 的日志是 JSONL，每一行都是一个 JSON 对象，包含：

- `timestamp`
- `level`
- `service`
- `event`
- `message`
- `trace_id`
- `span_id`
- `status_code`
- `error_type`
- `error_message`

按 trace_id 查询日志的价值：

- 过滤掉其他并发请求的干扰。
- 同时看到 Service A 和 Service B 的上下文。
- 把离散日志还原成一次完整请求故事。

常见判断：

- 出现 `inventory_db_lookup_failed`：根因倾向 Service B 库存查询失败。
- 出现 `order_failed`：Service A 业务失败，但需要继续看下游日志。
- slow 模式下 Service B 有完整日志且客户端耗时升高：根因倾向 B 查询变慢。

## 11. RCA 报告应该包含什么

一份合格的 Day48 RCA 报告至少包含：

- 告警背景：时间、模式、入口接口、HTTP 状态码、trace_id。
- Metrics 证据：P95 延迟或错误率异常。
- Trace 证据：A -> B 调用链和涉及服务。
- Logs 证据：同一个 trace_id 下的关键日志。
- RCA 结论：哪个服务更可能是根因。
- 处置建议：下一步查什么、先不要做什么。

本项目里 `collect_rca_evidence.py` 会自动生成这些结构，重点是让你练习“证据先行”的排障思路。

## 12. 为什么多源数据能降低误判

只看 Metrics：

- 能发现异常，但不知道原因。
- 容易把 Service A 当成根因。

只看 Logs：

- 语义丰富，但噪声巨大。
- 容易被无关 ERROR 误导。

只看 Trace：

- 能看到链路耗时，但不知道业务错误细节。

三者联合：

- Metrics 限定时间窗口。
- Trace 限定调用链位置。
- Logs 给出具体错误语义。

最终效果：

> Agent 的假设空间被压缩，误报和幻觉式 RCA 都会下降。

## 13. 面试三分钟说法

可以这样讲：

> 我在第 48 天把 Metrics、Logs、Traces 串成了一条完整的 AIOps 排障链路。Metrics 通过 Prometheus 和 Grafana 发现 Service A 的 P95 延迟或错误率异常；Trace 通过 OpenTelemetry 的 trace_id 和 span_id 还原 A 调用 B 的拓扑路径；Logs 通过 JSONL 结构化字段记录具体事件和错误信息。排障时我先看指标确认告警，再沿 Trace 找到耗时或错误的下游节点，最后用同一个 trace_id 精确检索日志，给出 RCA 结论。这样可以避免只看入口服务指标就误判 Service A 是根因，也能减少大模型 Agent 在海量日志里的幻觉和误报。

## 14. 常见问题

为什么报告里没有日志？

- Day47 的 A/B 服务可能没有启动。
- 请求没有返回 `trace_id`。
- `logs` 目录路径不对。
- 你先清空了 Day47 的日志文件。

为什么 slow 模式 HTTP 还是 200？

- slow 表示响应慢，不表示业务失败。
- 它更适合验证 P95 延迟异常。

为什么 error 模式 A 返回 502？

- B 内部返回 500。
- A 作为上游捕获到下游失败后，向客户端返回 502，表示 Bad Gateway / 下游不可用。

为什么不能直接重启 Service A？

- 因为 A 可能只是受害者。
- 如果根因在 B，重启 A 只会掩盖问题，无法修复下游故障。
