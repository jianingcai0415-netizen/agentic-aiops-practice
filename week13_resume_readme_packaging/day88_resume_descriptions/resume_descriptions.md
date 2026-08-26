# 简历项目描述

## 简洁版

Agentic AIOps 根因分析系统：基于 FastAPI 与本地证据适配器构建告警到 RCA 报告的诊断链路，融合指标、结构化日志、发布记录、服务拓扑和历史案例，并保留人工审批边界。

## 详细版

- 构建 Agentic AIOps RCA Demo：以 FastAPI 暴露健康检查与分析接口，使用确定性规则对告警、指标、日志、发布与拓扑证据进行根因候选排序。
- 将 Prometheus 指标、结构化日志、部署记录与服务依赖封装为 Tool Calling 风格的 JSON 工具输出；LLM Agent 只在证据约束下负责摘要，不直接执行高危修复。
- 设计 RAG 历史故障案例检索流程，结合 chunk、向量相似度与 metadata filter，为 RCA 报告提供可追溯参考。
