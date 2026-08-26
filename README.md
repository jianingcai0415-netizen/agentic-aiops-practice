# Agentic AIOps Practice

[![CI](https://github.com/jianingcai0415-netizen/agentic-aiops-practice/actions/workflows/ci.yml/badge.svg)](https://github.com/jianingcai0415-netizen/agentic-aiops-practice/actions/workflows/ci.yml)

## 项目定位

这是一个面向 Agentic AIOps 实习准备的 14 周工程训练项目。项目从 Python 日志分析和指标数据处理开始，逐步扩展到异常检测、FastAPI 微服务、Prometheus/Grafana 可观测性、结构化日志、LLM 告警摘要、Agent 工具调用、RAG 历史故障库，以及最终的 RCA 根因分析系统。

最终提交物是整个 14 周仓库，而不是只截取最后四周。各周保留从原始数据、微服务、可观测性到 Agent/RAG/RCA 的演进证据；其中可部署的 RCA 运行时核心位于：

```text
week12_final_project/
```

整个项目共同展示一条证据优先的 Agentic AIOps 诊断链路：

```text
告警输入
-> 查服务拓扑
-> 查指标
-> 查发布记录
-> 查结构化日志
-> 查历史相似故障
-> 输出 RCA 报告
```

## 快速开始

建议使用 Python 3.11。Docker 仅用于 Week06 的 Prometheus/Grafana 和 Week12 的容器化验收，不影响离线 RCA Demo。

安装依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

运行最终 RCA Demo：

```powershell
.\.venv\Scripts\python.exe .\week12_final_project\run_demo.py --alert-id ALERT-071-002
```

运行最终项目测试：

```powershell
cd .\week12_final_project
..\.venv\Scripts\python.exe -m pytest .\tests -q
```

从仓库根目录一次性验收自动化测试覆盖的核心链路：

```powershell
.\.venv\Scripts\python.exe -m pytest .\week02_health_checker\day14_tests .\week08_llm_alert_summarizer\day55_context_compression .\week11_rca_agent\tests .\week12_final_project\tests .\week13_resume_readme_packaging .\week14_interview_sprint\tests -q -p no:cacheprovider
```

这条命令覆盖 RCA 数据契约与规则、最终项目工具/API/E2E、交付包装质量以及面试练习脚本。Week01–10 的代码和数据同样属于最终项目，负责证明日志分析、异常检测、可观测性、LLM 工程、Agent 工具与 RAG 是如何逐层汇入 RCA。每日目录都保留可运行产物和对应 README；第 12 周共享业务代码统一放在 `aiops_rca/` 包中。

启动 API：

```powershell
cd .\week12_final_project
..\.venv\Scripts\python.exe -m uvicorn aiops_rca.api:app --reload --port 8012
```

浏览器打开：

```text
http://127.0.0.1:8012/docs
```

## 项目路线

| 周次 | 主题 | 产出 |
| --- | --- | --- |
| [Week01](week01_log_analyzer/README.md) | Python 日志分析 | 日志读取、过滤、统计 |
| [Week02](week02_health_checker/README.md) | FastAPI 健康检查 | 基础 API 与 `/health` |
| [Week03](week03_ml_basic/README.md) | 数据分析与机器学习基础 | `metrics.csv`、清洗、可视化、特征工程 |
| [Week04](week04-time-series-anomaly-detection/README.md) | 时序异常检测 | Z-score、Rolling Z-score、Isolation Forest 对比 |
| [Week05](week05_aiops_observability_basics/README.md) | 可观测性基础 | Metrics、Logs、Traces、Alert、Incident、RCA |
| [Week06](week06_prometheus_grafana_alert/README.md) | Prometheus/Grafana/Alert | 指标埋点、PromQL、大盘、告警规则 |
| [Week07](week07_logs_traces_demo/README.md) | Logs 与 Traces | JSON 日志、trace_id、日志查询、OpenTelemetry 概念 |
| [Week08](week08_llm_alert_summarizer/README.md) | LLM 告警摘要 | Prompt、结构化输出解析、上下文压缩、真实模型调用 |
| [Week09](week09_agent_tool_calling/README.md) | Agent Tool Calling | 指标、日志、发布、拓扑工具与固定流程 Agent |
| [Week10](week10_rag_incident_knowledge_base/README.md) | RAG 历史故障库 | Markdown 案例、chunk、embedding、metadata filter |
| [Week11](week11_rca_agent/README.md) | RCA Agent | 多源证据融合与根因候选排序 |
| [Week12](week12_final_project/README.md) | 工程化最终项目 | 包结构、配置、测试、API、Docker |
| [Week13](week13_resume_readme_packaging/README.md) | 简历与 GitHub 包装 | 项目亮点、架构图、简历描述、Demo 剧本 |
| [Week14](week14_interview_sprint/README.md) | 面试冲刺 | 高频问答、手写题、模拟面试、总复盘 |

## 核心能力展示

### 1. 指标异常检测

Week04 对比统计方法和机器学习方法：

- 全局 Z-score：简单但容易受趋势和异常值影响。
- Rolling Z-score：适合动态基线和单指标突刺。
- Isolation Forest：适合 CPU、QPS、Latency 等多指标交叉异常。

### 2. 微服务可观测性

Week05-Week07 使用 FastAPI 模拟 `service_a -> service_b` 调用链，并补充：

- `/health` 健康检查。
- `/metrics` Prometheus 指标暴露。
- Counter、Gauge、Histogram 指标类型。
- JSON 结构化日志。
- trace_id 跨服务透传。

### 3. Agentic RCA

Week08-Week12 将 LLM 和 Agent 接入排障链路，但严格保留证据边界：

- LLM 不直接猜测系统状态。
- Python 工具负责查询 Metrics、Logs、Deployments、Topology。
- RAG 提供历史故障案例参考。
- RCA 报告必须包含证据、置信度和建议动作。
- 高危修复保留 Human-in-the-loop。

## 推荐重点查看

- [最终工程项目](week12_final_project/README.md)
- [RCA Agent 原型](week11_rca_agent/README.md)
- [GitHub 与简历包装](week13_resume_readme_packaging/README.md)
- [面试冲刺与代码练习](week14_interview_sprint/README.md)
- [RAG 周复盘](week10_rag_incident_knowledge_base/day70_week_review/README.md)
- [Agent 工具调用周复盘](week09_agent_tool_calling/day63_week_review/README.md)
- [LLM 告警摘要周复盘](week08_llm_alert_summarizer/day56_week_review/README.md)

## 简历表述

Agentic AIOps 根因分析系统：基于 FastAPI、Prometheus、结构化日志和 RAG，构建从告警到 RCA 报告的诊断链路，支持指标/日志/发布/拓扑多源证据融合与可解释根因排序。

## 项目边界

当前项目为了离线复现，在工程化阶段使用本地 JSON/CSV 适配器模拟 Prometheus、日志库、CMDB 和 CI/CD 发布系统；Week05–07 仍保留真实 FastAPI `/metrics`、Prometheus/Grafana 配置、结构化日志和 Trace 练习。生产接入不能简单理解为“只换 URL”，还需要补充鉴权、超时重试、服务发现、限流、审计、数据保留策略和人工审批，但工具输入输出 JSON 契约可以保持稳定。

## 自动化与安全

GitHub Actions 会在推送和 Pull Request 时执行核心测试、Python 编译检查和仓库交付审计。CI 使用轻量的 `requirements-ci.txt`，完整本地学习环境使用根目录 `requirements.txt`。

项目中的告警、日志、Trace、发布记录和服务名均为模拟数据。API Key 只允许通过环境变量传入；RCA 输出是诊断建议，不会自动执行回滚、重启或删除资源。详细边界见 [SECURITY.md](SECURITY.md)。
