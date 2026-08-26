# Week 12：Agentic AIOps RCA 工程化项目

本周把第 11 周的“能给出根因假设”的 RCA 思路重构为可测试、可配置、可 API 化、可容器运行的 Python 项目。项目仍使用本地 JSON 数据，因此任何同学克隆仓库后都能复现实验；未来只需要替换 `aiops_rca/tools/` 中的适配器，即可接入 Prometheus、日志平台、CMDB、CI/CD 和历史故障库。

## 1. 项目定位与边界

输入是一条 Prometheus/Alertmanager 风格的告警；系统依次收集拓扑、黄金指标、错误日志、发布记录和历史案例，再用可解释规则对候选根因排序，输出结构化 RCA 报告。

这不是自动化重启或回滚工具。`actions` 只给出建议，最终处置保留给服务负责人，体现 Human-in-the-loop 的生产安全边界。

```text
Alert JSON
   |
   v
FastAPI / CLI -> RCAService
   |              |
   |              +-> tools: topology / metrics / deployments / logs / history
   |                              |
   +------------------------------+-> local JSON evidence adapters
                                      |
                                      v
                              RuleEvaluator -> RCAReport JSON
```

## 2. 目录与职责

| 路径 | 职责 |
| --- | --- |
| `aiops_rca/config.py` | 从环境变量加载并校验数据路径、时间窗口、阈值、Top N 限制。 |
| `aiops_rca/models.py` | Alert、API 请求和 RCA 报告的 Pydantic 数据契约。 |
| `aiops_rca/tools/` | 本地 JSON 适配器；只负责读取和归一化指标、日志、发布、拓扑、历史案例。 |
| `aiops_rca/agent/` | 固定顺序取证、可解释规则评分、报告生成与持久化。 |
| `aiops_rca/repositories/` | 原子写入的 JSON 报告仓库，支持 get/list。 |
| `aiops_rca/observability/` | JSON 日志、request_id 上下文、中间件和 Prometheus 指标。 |
| `aiops_rca/api/` | 应用工厂、版本化异步分析路由、健康/就绪/指标端点。 |
| `data/` | 可复现的静态证据，不依赖外部监控基础设施。 |
| `tests/` | 配置、工具、服务、API 和端到端测试。 |
| `scripts/run_e2e.py` | 启动真实 Uvicorn 子进程，完成提交、轮询、读取报告和进程清理。 |
| `Dockerfile`、`docker-compose.yml` | 可复现容器运行与健康检查。 |

## 3. 快速开始

以下命令都在 **PowerShell 终端** 中执行。先进入本周目录：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
..\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

运行默认告警 `ALERT-071-002`。它模拟 service_a 延迟升高，但下游 service_b 的数据库锁等待、错误日志和临近发布共同构成更强证据：

```powershell
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-002
```

预期终端打印 JSON；其中 `root_cause_hypothesis.service` 为 `service_b`，`confidence` 接近 `0.99`。报告默认保存在 `reports/ALERT-071-002_final_report.json`。

要通过 API 运行，先在 **终端** 启动服务：

```powershell
..\.venv\Scripts\python.exe -m uvicorn aiops_rca.api:app --reload --port 8012
```

然后在 **浏览器** 打开 [Swagger 文档](http://127.0.0.1:8012/docs)。`/health` 验证进程存活，`/ready` 验证数据目录和报告目录可用，`/metrics` 暴露 Prometheus 文本。主接口是 `POST /api/v1/analyses`：点击 `Try it out`，输入如下请求体后点击 Execute：

```json
{
  "alert": {
    "alert_id": "ALERT-071-002",
    "alert_name": "ServiceAHighLatency",
    "service": "service_a",
    "severity": "critical",
    "starts_at": "2026-08-15T10:10:00",
    "metric": "p95_latency_seconds",
    "current_value": 4.8,
    "threshold": 1.0,
    "description": "Order API p95 latency spiked while downstream inventory calls became slow."
  }
}
```

该接口返回 HTTP 202 和 `analysis_id`。再调用 `GET /api/v1/analyses/{analysis_id}` 读取持久化报告，或调用 `GET /api/v1/reports` 查看最近报告。同步的 `POST /analyze` 仅作为向后兼容接口保留，已经标记为 deprecated。

## 4. 一键验证

下面命令都在 **PowerShell 终端** 执行：

```powershell
..\.venv\Scripts\python.exe -m pytest .\tests -q -p no:cacheprovider
..\.venv\Scripts\python.exe .\scripts\run_e2e.py --alert-id ALERT-071-002
.\scripts\run_demo.ps1 -AlertId ALERT-071-003
```

第一条验证配置、每日产物、重试工具、原子仓库、可观测性、服务和 API；第二条选择空闲端口，启动真实 Uvicorn，轮询 `/ready`，向 `/api/v1/analyses` 提交告警，再读取报告并在 `finally` 中关闭子进程；第三条依次运行 CLI Demo 与 API E2E。脚本不需要浏览器，也不会遗留长期运行的 Uvicorn 进程。

## 5. Docker 与 Compose

Docker 命令同样在 **PowerShell 终端** 执行，且要求 Docker Desktop 已启动：

```powershell
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://127.0.0.1:8012/health
docker compose down
```

服务健康后，在 **浏览器** 打开 [容器 API 文档](http://127.0.0.1:8012/docs)。Compose 把宿主机的 8012 映射到容器的 8000，并对容器内 `/health` 执行健康检查。

## 6. 配置

复制 `.env.example` 的内容到当前 PowerShell 会话，或直接设定单项环境变量。不要把真实密钥写进仓库；本周默认不需要任何 API Key。

```powershell
$env:AIOPS_ERROR_RATE_THRESHOLD = "0.20"
$env:AIOPS_MAX_TOP_ERRORS = "3"
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-001
```

配置在 `Settings.from_env()` 中被校验：时间窗口必须大于零，错误率阈值必须在 `(0, 1]`，数据目录必须包含六份演示 JSON。这样错误配置会在启动时失败，而不会静默产出误导性报告。

## 7. 验收与面试复盘

验收标准：包边界清晰；CLI 和 API 返回同一份报告契约；测试覆盖配置、每个本地适配器、重试降级、持久化、编排、Prometheus 指标和 HTTP 生命周期；Docker 配置以非 root 用户暴露 `/docs` 并持久化报告卷；报告含证据、置信度、建议和限制。

面试可这样概括：我将 RCA 的数据访问与推理解耦，使用可替换的 evidence adapters 聚合指标、日志、拓扑、发布和历史故障；`RCAService` 编排固定 SOP 并通过透明规则评分，而 FastAPI 只负责输入输出契约。因为核心报告来自确定性证据链，LLM 即使后续加入也只能做证据约束下的总结，不能直接执行高危修复动作。

## 8. 当前限制与生产升级

本项目的 JSON 是静态教学数据，规则权重不是统计学因果证明，历史案例匹配还没有接入生产向量库。生产升级路径是：将 `MetricsTool` 换为 Prometheus PromQL 客户端，将 `LogTool` 换为 Elasticsearch/Loki，将 `TopologyTool` 接 CMDB 或 OpenTelemetry 服务图，将 `DeploymentTool` 接 GitLab/Jenkins，并在报告进入处置流程前增加审批、审计与权限隔离。

每日学习入口见 `day78_project_structure` 到 `day84_engineering_review`。
