# Day57 - Agent 基础概念与工具接口设计

## 1. 今日目标

从 Week08 的“LLM 告警总结助手”升级到 Week09 的“可调用工具的 AIOps Agent”。

第 57 天不急着实现真实查询逻辑，重点是定义：

- Agent 的 ReAct 流程
- AIOps 排障 SOP
- 工具接口 Schema
- Agent 与普通 Chatbot 的区别

## 2. ReAct 流程

```mermaid
flowchart TD
    A[Prometheus Alert / alert.json] --> B[Thought: 判断先查什么]
    B --> C[Act: 调用 query_metrics]
    C --> D[Observe: 获取 QPS / 错误率 / P95 / CPU]
    D --> E[Thought: 判断是否需要查日志]
    E --> F[Act: 调用 search_error_logs]
    F --> G[Observe: 获取 Top N ERROR 日志和 trace_id]
    G --> H[Thought: 判断是否与发布有关]
    H --> I[Act: 调用 query_deployments]
    I --> J[Observe: 获取近期发布记录]
    J --> K[生成 RCA 诊断报告]
```

## 3. 工具列表

| 工具 | 作用 | 后续实现日 |
|---|---|---|
| `query_metrics` | 查询服务指标，如 QPS、错误率、P95 延迟、CPU | Day58 |
| `search_error_logs` | 查询结构化 ERROR 日志和 Top N 高频错误 | Day59 |
| `query_deployments` | 查询近期发布、配置变更、镜像升级 | Day60 |

## 4. Agent 排障 SOP

1. 接收告警：读取 `alert.json`，确定 `service`、`metric`、`starts_at`。
2. 查指标：判断是流量异常、错误率异常、延迟异常还是资源瓶颈。
3. 查日志：根据时间窗口和服务名查询 ERROR 日志。
4. 查发布：确认告警前后是否有发布或配置变更。
5. 生成报告：基于证据输出 RCA，不允许凭空猜测。

## 5. Agent vs Chatbot

Chatbot 是被动问答系统，只能根据用户输入生成文本。

Agent 是目标驱动系统，具备：

- 规划能力：决定下一步查什么。
- 工具调用能力：调用外部系统获取事实。
- 观察能力：读取工具返回结果。
- 循环能力：根据新证据继续推理。
- 终止能力：证据足够后输出最终报告。

在 AIOps 中，Agent 不能凭空判断根因，必须通过 Metrics、Logs、Traces、Deployment Records 收集证据。
