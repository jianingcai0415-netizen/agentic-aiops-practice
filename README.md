# Agentic AIOps Practice

[![CI](https://github.com/jianingcai0415-netizen/agentic-aiops-practice/actions/workflows/ci.yml/badge.svg)](https://github.com/jianingcai0415-netizen/agentic-aiops-practice/actions/workflows/ci.yml)

## 项目定位

这是一个面向 Agentic AIOps 实习准备的完整工程项目，覆盖指标异常检测、FastAPI 微服务、Prometheus/Grafana 可观测性、结构化日志、LLM 告警摘要、Agent 工具调用、RAG 历史故障库，以及最终的 RCA 根因分析系统。

仓库保留从数据处理、可观测性到 Agent/RAG/RCA 的演进代码；可部署的 RCA 运行时核心位于：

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

建议使用 Python 3.11。Docker 用于 Prometheus/Grafana 和最终项目的容器化验收，不影响离线 RCA Demo。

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

这条命令覆盖 RCA 数据契约与规则、工具/API/E2E、交付质量以及核心练习脚本。各阶段目录保留可运行产物和对应 README；最终共享业务代码统一放在 `aiops_rca/` 包中。

启动 API：

```powershell
cd .\week12_final_project
..\.venv\Scripts\python.exe -m uvicorn aiops_rca.api:app --reload --port 8012
```

浏览器打开：

```text
http://127.0.0.1:8012/docs
```

## 技术路线

```text
数据与异常检测
-> 微服务与可观测性
-> LLM、Agent Tools 与 RAG
-> 多源证据融合、RCA API 与工程化交付
```

仓库按能力阶段组织，目录和文件统一使用英文命名；各目录中的 README 负责保留具体实验过程与运行方法。

## 核心能力展示

### 1. 指标异常检测

对比统计方法和机器学习方法：

- 全局 Z-score：简单但容易受趋势和异常值影响。
- Rolling Z-score：适合动态基线和单指标突刺。
- Isolation Forest：适合 CPU、QPS、Latency 等多指标交叉异常。

### 2. 微服务可观测性

使用 FastAPI 模拟 `service_a -> service_b` 调用链，并补充：

- `/health` 健康检查。
- `/metrics` Prometheus 指标暴露。
- Counter、Gauge、Histogram 指标类型。
- JSON 结构化日志。
- trace_id 跨服务透传。

### 3. Agentic RCA

将 LLM 和 Agent 接入排障链路，但严格保留证据边界：

- LLM 不直接猜测系统状态。
- Python 工具负责查询 Metrics、Logs、Deployments、Topology。
- RAG 提供历史故障案例参考。
- RCA 报告必须包含证据、置信度和建议动作。
- 高危修复保留 Human-in-the-loop。

## 项目边界

当前项目为了离线复现，在工程化阶段使用本地 JSON/CSV 适配器模拟 Prometheus、日志库、CMDB 和 CI/CD 发布系统，同时保留真实 FastAPI `/metrics`、Prometheus/Grafana 配置、结构化日志和 Trace 练习。生产接入不能简单理解为“只换 URL”，还需要补充鉴权、超时重试、服务发现、限流、审计、数据保留策略和人工审批，但工具输入输出 JSON 契约可以保持稳定。

## 自动化与安全

GitHub Actions 会在推送和 Pull Request 时执行核心测试、Python 编译检查和仓库交付审计。CI 使用轻量的 `requirements-ci.txt`，完整本地学习环境使用根目录 `requirements.txt`。

项目中的告警、日志、Trace、发布记录和服务名均为模拟数据。API Key 只允许通过环境变量传入；RCA 输出是诊断建议，不会自动执行回滚、重启或删除资源。详细边界见 [SECURITY.md](SECURITY.md)。
