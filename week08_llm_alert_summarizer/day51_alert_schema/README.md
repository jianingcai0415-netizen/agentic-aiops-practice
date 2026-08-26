# Day 51 - 告警数据结构设计

## 1. 今日目标

第 51 天的核心任务是设计 `alert.json`，也就是 AIOps Agent 接收到的第一份“物证清单”。

一个告警 JSON 不能只写“系统出错了”，而要提供足够的结构化锚点，让后续程序能自动查询 Metrics、Logs、Traces。

## 2. 必须字段

| 字段 | 含义 | Agent 作用 |
| --- | --- | --- |
| `alert_name` | 告警名称 | 判断故障性质 |
| `service` | 服务名 | 确定排查空间 |
| `severity` | 严重级别 | 决定处理优先级 |
| `starts_at` | 告警开始时间 | 确定日志和 Trace 查询窗口 |
| `metric` | 触发指标 | 知道是哪类指标异常 |
| `value` | 当前值 | 判断异常程度 |
| `threshold` | 阈值 | 判断越线幅度 |

## 3. 诊断最小三锚点

如果极限精简，AIOps Agent 至少需要：

1. `service`：空间锚点，知道查哪个服务。
2. `starts_at`：时间锚点，知道查哪个时间窗口。
3. `alert_name` 或 `metric`：语义锚点，知道问题类型。

没有 `service`，Agent 不知道查哪里。

没有 `starts_at`，Agent 不知道查什么时候。

没有 `metric` 或 `alert_name`，Agent 不知道该走哪条诊断分支。

## 4. 和第 50 天的关系

第 50 天解决的是：为什么 LLM 必须基于证据，而不能凭空判断。

第 51 天解决的是：这份证据应该以什么 JSON 结构传给 LLM / Agent。

后续第 52 天会把这份 `alert.json` 拼进 Prompt 模板中。