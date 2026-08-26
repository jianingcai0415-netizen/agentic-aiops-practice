# Day 84：工程化复盘与 GitHub 提交检查

## 学习目标

把本周的“代码能跑”转为可交付工程质量：结构可读、配置可控、行为可测、接口可接、环境可复现、结论可审计。它连接了前 11 周的观测与 RCA，也为后续 RAG、LLM Agent 和项目包装提供稳定底座。

## 本周工程闭环

```text
Local alert -> Pydantic schema -> RCAService
  -> topology / metrics / deployment / logs / history adapters
  -> transparent RuleEvaluator -> RCAReport
  -> CLI JSON | FastAPI JSON | Docker container
```

核心治理原则：事实源与规则分离、配置与代码分离、传输层与服务层分离、测试与 Demo 同时存在、建议与执行隔离。最后一条尤其重要：Agent 输出不应直接执行回滚、删除或重启；报告只辅助人类决策。

## 最终检查命令

先运行交付面审脚本，检查 README、API、Agent、测试、Docker 和 E2E 入口是否齐全：

```powershell
..\.venv\Scripts\python.exe .\day84_engineering_review\engineering_audit.py
```

以下均在 **PowerShell 终端**：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
..\.venv\Scripts\python.exe -m pytest .\tests -q -p no:cacheprovider
$pythonFiles = Get-ChildItem .\aiops_rca, .\scripts -Recurse -Filter *.py | Select-Object -ExpandProperty FullName
$pythonFiles += (Resolve-Path .\run_demo.py).Path
& ..\.venv\Scripts\python.exe -m py_compile $pythonFiles
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-002
..\.venv\Scripts\python.exe .\scripts\run_e2e.py --alert-id ALERT-071-002
```

若需人工检查 HTTP 文档，先在 **终端** 启动 Uvicorn：

```powershell
..\.venv\Scripts\python.exe -m uvicorn aiops_rca.api:app --reload --port 8012
```

再在 **浏览器** 打开 [http://127.0.0.1:8012/docs](http://127.0.0.1:8012/docs)。浏览器用于交互式 API 验证；pytest、编译、CLI、Docker 都应在终端执行。

## 验收清单

- `aiops_rca/tools/` 有 5 类本地 JSON 适配器，未把读取逻辑塞回 API 或规则层。
- `Settings.from_env()` 会拒绝非法窗口、阈值和缺失的数据文件。
- 测试覆盖配置、工具、重试、仓库、可观测性、服务、API、端到端流程，当前共 35 项。
- `/health`、`/ready`、`/metrics` 与版本化分析 API 存在，响应使用 Pydantic 契约。
- Dockerfile、Compose、healthcheck、`.dockerignore` 和 requirements 完整。
- 生成报告可追溯到每类证据，并写明规则局限和人工审批边界。

## 五分钟面试讲解

我先把 RCA 的事实采集抽象为 `tools`：指标、日志、发布、拓扑、历史案例分别有独立适配器。随后 `RCAService` 固定执行 SRE 排障 SOP，优先识别依赖拓扑，再融合黄金指标、错误日志和发布时序，用透明规则产出候选根因及证据。FastAPI 通过版本化异步接口接入告警平台，JSON 仓库负责原子持久化，结构化日志和 Prometheus 指标观测诊断服务自身，真实 Uvicorn E2E 验证 HTTP 生命周期。整个系统只产出建议，绝不自动高危处置。

## 当前限制与下一步

本项目是本地可复现 Demo，不应声称已经接入真实 Prometheus、Loki、Jaeger 或生产 CI/CD。下一阶段可让 Tools 真实请求这些平台，增加 trace 关键路径、历史案例向量检索、基于证据的 LLM 摘要和审批工作流；但每个升级都应保留本周建立的配置校验、测试和审计边界。
