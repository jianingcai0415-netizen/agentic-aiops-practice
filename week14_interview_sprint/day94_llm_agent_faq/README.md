# Day 94：LLM Agent 高频问题与工具边界

## Agent 和 Chatbot 有什么区别？

Chatbot 主要被动回答问题；Agent 是目标驱动的状态机，能根据目标调用工具、观察结果、继续推理，直到输出结论。

## 为什么 Agent 不能凭空诊断？

LLM 没有实时私有系统状态。它不知道今天 service_b 是否发布、数据库是否锁表。所有判断必须由 Metrics、Logs、Traces、Deployments、Topology 和 RAG 证据锚定。

## Tool Calling 的价值是什么？

Tool Calling 给 LLM 手和眼。模型负责决定或使用工具，Python 工具负责真实查询外部环境，并返回结构化 JSON。

## 如何降低幻觉？

使用证据优先、结构化输出、日志引用、RAG 历史案例、服务拓扑硬约束和 Human-in-the-loop。模型不能编造未出现在证据中的服务名、IP 或错误。

## 为什么 RAG 不等于微调？

RAG 知识可实时更新、可权限隔离、可引用来源。微调适合学习表达风格或稳定模式，不适合每天变化的企业故障库。

## 固定流程 Agent 和自主 Agent 的区别？

固定流程控制流在 Python 代码中，稳定可审计；自主 Agent 控制流在 LLM 中，灵活但有死循环和幻觉风险。生产早期应先做固定流程。

## 可执行练习

`tool_sequence_case.json` 描述 Agent 计划调用的四个工具以及当前证据中真实存在的服务。`agent_practice.py` 校验两类风险：

1. 工具顺序是否符合拓扑 -> 指标 -> 发布 -> 日志的固定取证流程。
2. 模型是否尝试查询证据中不存在的服务，防止凭空扩展故障组件。
3. 是否混入重启、回滚、删除 Pod、执行 Shell 等高危工具，并输出 Safety、Grounding、Completeness 三类评分。

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day94_llm_agent_faq\agent_practice.py
```

合法计划输出 `valid=true`、`next_action=summarize_with_evidence` 和满分安全/证据评分。若把第一个工具改成 `query_logs`，把服务改成 `invented_service`，或加入 `restart_service`，输出必须拒绝执行并要求修复计划。

## 高频追问

### Prompt 为什么不能替代 Schema 校验？

Prompt 只能提高模型遵守格式的概率，不能提供确定性保证。程序仍需解析 JSON、校验必填字段、限制枚举和值域，并在失败时重试或降级到人工流程。

### RAG 如何降低幻觉？

RAG 把企业内部的历史案例作为可引用上下文，缩小模型假设空间。但检索也可能召回错误案例，因此还要使用服务和故障域 Metadata 前置过滤、相似度阈值、来源 ID 和“历史仅供参考”的 Prompt 隔离。

### Agent 工具为什么返回 JSON？

JSON 消除自然语言歧义，便于下一工具复用字段、执行 Schema 校验、记录审计轨迹，并减少无效 Token。错误也应返回结构化对象，让 Agent 有机会纠正参数，而不是直接崩溃。

## 实习面试表达

我的 Agent 不是让 LLM 直接访问生产系统。Python 工具负责真实查询并返回结构化证据，固定工作流负责调用上限和顺序，LLM 只在证据齐全后做语义总结。最终根因必须引用 evidence ID；未知组件、越权参数和高危动作由代码层拒绝，自动修复保留人工审批。

## 验收

- [ ] 能区分 Chatbot、固定流程 Agent 和 ReAct Agent。
- [ ] 能解释 Prompt、Tool Schema、Observation 和 Structured Output。
- [ ] 能运行合法与非法工具序列演示。
- [ ] 能列出反幻觉、权限、循环上限和人工审批措施。
