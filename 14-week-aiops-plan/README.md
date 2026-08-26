# 14 周大模型 Agentic AIOps 实习准备计划

## 使用方式

这套计划按「知识 + 项目」双线推进，每周 7 天，每天都有明确产出。建议每天投入 3-4 小时：

- 40% 时间：基础知识学习和笔记。
- 50% 时间：动手编码和调试。
- 10% 时间：复盘、README、提交记录。

## 总目标

14 周后，你应该具备以下能力：

1. 能用 Python 独立完成脚本、API、数据处理和简单测试。
2. 能实现时间序列指标异常检测和日志异常分析。
3. 理解 Metrics、Logs、Traces、Alert、RCA 等 AIOps 核心概念。
4. 能搭建 FastAPI + Prometheus + Grafana 的可观测性 Demo。
5. 能设计一个面向告警诊断的 LLM Agent，支持工具调用、日志检索、指标查询和根因报告生成。
6. 能把项目整理成 GitHub 简历项目，并在面试中讲清楚设计、实现和不足。

## 每周主题

| 周数 | 主题 | 主要产出 |
|---|---|---|
| 第 1 周 | Python 文件处理与日志分析 | 日志分析工具 |
| 第 2 周 | requests、FastAPI 与健康检查 | 接口健康检查工具 |
| 第 3 周 | 数据分析与机器学习基础 | 指标数据探索 Notebook |
| 第 4 周 | 时间序列异常检测 | 指标异常检测系统 |
| 第 5 周 | AIOps 与可观测性基础 | FastAPI 微服务 Demo |
| 第 6 周 | Prometheus、Grafana、告警 | 可观测性监控 Demo |
| 第 7 周 | 日志分析与 OpenTelemetry | 日志/链路追踪 Demo |
| 第 8 周 | LLM API、Prompt、结构化输出 | 告警总结助手 |
| 第 9 周 | Tool Calling 与 Agent 架构 | AIOps 工具调用 Agent |
| 第 10 周 | RAG 与历史故障案例库 | 故障案例检索模块 |
| 第 11 周 | 根因分析 RCA | 告警根因分析 Agent |
| 第 12 周 | 工程化、测试、Docker | 可运行项目仓库 |
| 第 13 周 | 简历、README、项目包装 | 简历项目材料 |
| 第 14 周 | 面试冲刺与查漏补缺 | 面试题库和项目讲稿 |

## 产出目录建议

```text
aiops-practice/
  week01_log_analyzer/
  week02_health_checker/
  week03_ml_basics/
  week04_metric_anomaly_detection/
  week05_observability_service/
  week06_prometheus_grafana_demo/
  week07_logs_traces_demo/
  week08_llm_alert_summarizer/
  week09_aiops_agent_tools/
  week10_incident_rag/
  week11_rca_agent/
  week12_final_project/
  week13_resume_package/
  week14_interview_review/
```

## 每日固定流程

1. 先自己写 30 分钟，不会再问 AI。
2. 问 AI 时只问一个小问题，不让 AI 直接生成完整项目。
3. 每天至少运行一次代码，保证不是只看不练。
4. 每天写 5 行学习日志：完成了什么、卡在哪里、理解了什么。
5. 每周最后一天必须整理 README 和复盘问题。

## AI 使用规则

- 可以让 AI 解释概念、检查代码、给最小示例。
- 不要让 AI 一次性生成完整项目。
- AI 生成的代码必须逐行读懂。
- 面试前必须能不用 AI 讲清楚核心函数和系统流程。
