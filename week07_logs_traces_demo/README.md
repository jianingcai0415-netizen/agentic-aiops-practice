# Week 07: 结构化日志与链路追踪

## 本周目标

把纯文本日志升级为 JSON 日志，通过 `trace_id` 和 `span_id` 关联跨服务调用，并实现时间窗口查询、错误聚合、OpenTelemetry 基础接入与 Metrics/Logs/Traces 联合 RCA。

## 数据链路

```text
Prometheus 告警给出时间窗口
-> Trace 锁定慢服务与关键路径
-> trace_id 精确检索 JSON Logs
-> Top N 错误聚合
-> 联合 RCA 报告
```

## 每日入口

| 天数 | 目录 | 重点 |
| --- | --- | --- |
| Day43 | `day43_structured_logging/` | JSON Schema、Request ID、Trace ID |
| Day44 | `day44_log_query_tool/` | 时间/服务/级别/关键字查询 |
| Day45 | `day45_log_error_aggregation/` | 错误签名与 Top N 收敛 |
| Day46 | `day46_opentelemetry_basics/` | Trace、Span、Context Propagation |
| Day47 | `day47_trace_log_correlation/` | Trace-Log Correlation |
| Day48 | `day48_joint_rca_report/` | 三大支柱联合排障 |
| Day49 | `day49_sum_up/` | 周总结与面试表达 |

## 实习重点

Metrics 回答“何时、发生了什么”，Traces 回答“问题在哪个节点”，Logs 回答“为什么发生”。三者必须在时间、服务和 Trace ID 上相互印证，避免把同时出现但无因果关系的错误当作根因。
