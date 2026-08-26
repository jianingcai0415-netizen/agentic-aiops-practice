# Week 09: Agent 工具调用

## 本周目标

把指标、日志、发布记录和服务拓扑封装为结构化 Agent Tools，并通过固定工作流收集证据。控制流由 Python 掌握，LLM 只在证据齐备后生成总结，保证流程可解释、可终止、可测试。

## 工具链

```text
alert.json
-> query_dependencies()
-> query_metrics()
-> query_deployments()
-> query_logs()
-> evidence package
-> LLM / deterministic report
```

## 每日入口

| 天数 | 目录 | 工具或能力 |
| --- | --- | --- |
| Day57 | `day57_agent_basics/` | ReAct、Tool Schema、状态机 |
| Day58 | `day58_metrics_tool/` | 黄金指标查询与聚合 |
| Day59 | `day59_logs_tool/` | Top N + Sample 日志适配器 |
| Day60 | `day60_deployments_tool/` | 发布记录与时间因果线索 |
| Day61 | `day61_dependency_tool/` | 上下游拓扑与爆炸半径 |
| Day62 | `day62_fixed_workflow_agent/` | 四工具固定编排 |
| Day63 | `day63_week_review/` | 可审计执行轨迹与周复盘 |

## 工程边界

工具返回 JSON 而不是散文，并对时间跨度、结果数量和非法参数设置硬限制。工具错误应作为结构化 Observation 返回，让 Agent 可以调整参数，而不是让整个进程崩溃。
