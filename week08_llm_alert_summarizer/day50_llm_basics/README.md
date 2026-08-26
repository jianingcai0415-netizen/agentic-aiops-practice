# Day 50 - LLM 应用基础与 AIOps 告警上下文

## 1. 今日目标

第 50 天开始进入 LLM + AIOps 阶段。今天不急着调用真实大模型 API，而是先建立三个核心意识：

- Prompt 是有结构约束的自然语言程序。
- LLM 不能凭空诊断，必须基于 Metrics、Logs、Traces 证据。
- LLM 的输出必须结构化，才能被后续程序继续处理。

## 2. LLM 在 AIOps 中适合做什么

适合：

- 告警摘要：把 PromQL 告警翻译成人能读懂的故障描述。
- 日志解释：把复杂错误日志总结成可能原因。
- 证据整合：把 Metrics、Trace、Logs 整合成 RCA 初稿。
- 工单提取：从自然语言报障中提取 service、severity、symptom 等字段。

不适合：

- 没有证据时凭空猜根因。
- 直接执行高危命令。
- 替代 Prometheus / Grafana / OpenTelemetry 等确定性系统。
- 在无人审核时自动重启、删除、回滚生产服务。

## 3. Prompt 的四段结构

一个合格的 AIOps Prompt 通常包含：

| 模块 | 作用 |
| --- | --- |
| Persona | 设定角色，例如资深 SRE / AIOps 工程师 |
| Task | 明确任务，例如总结告警、判断可疑服务 |
| Context | 提供证据，例如指标快照、日志片段、Trace 链路 |
| Format | 限制输出格式，例如必须输出 JSON |

核心原则：

> 没有 Context 的 LLM 是猜测器，有证据约束的 LLM 才能成为 Agent 的推理模块。

## 4. 为什么要结构化输出

LLM 默认喜欢输出自然语言，但后续系统需要机器可读结果。

例如后续 Agent 需要读取：

- `summary`
- `suspected_service`
- `severity`
- `evidence`
- `next_steps`
- `confidence`
- `needs_human_review`

所以必须要求 LLM 输出 JSON，而不是一大段散文。

## 5. 与前几周的关系

| 前置能力 | 本周用途 |
| --- | --- |
| Day39 PromQL | 给 LLM 提供指标异常证据 |
| Day41 Alert Rules | 唤醒 LLM Agent |
| Day43 JSON Logs | 给 LLM 提供结构化日志上下文 |
| Day44 Log Query | 过滤日志，避免上下文爆炸 |
| Day45 Top N Errors | 聚合高频错误，压缩输入 Token |
| Day47 Trace + Log | 用 trace_id 串起跨服务证据 |
| Day48 RCA Report | 为 LLM 总结报告提供模板 |

## 6. 今日验收

你需要能说清楚：

> LLM 适合做告警总结、证据整合和 RCA 初稿生成，但不适合在没有 Metrics、Logs、Traces 证据的情况下凭空判断根因，也不应该无监管执行高危操作。