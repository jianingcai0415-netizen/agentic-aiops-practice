# Day 81：FastAPI 封装与 Alertmanager 接入点

## 学习目标

把 `RCAService.analyze()` 暴露为可被告警平台、前端或未来 Agent 调用的 HTTP 接口。API 化不改变 RCA 核心逻辑；它只负责把网络 JSON 变成受验证的数据模型，再把报告返回。

## 核心理论

`create_app(settings)` 是应用工厂：测试可注入临时 `Settings`，生产可从环境读取设置。`POST /api/v1/analyses` 使用 `AnalyzeRequest` 校验告警字段，返回 202 与 `analysis_id`，后台任务完成后由 GET 接口读取持久化报告。这样 Alertmanager Webhook 的格式错误会得到 422，而不是在推理过程里出现难以定位的 KeyError。`POST /analyze` 仅作同步兼容接口。

## 文件流

```text
Browser / Alertmanager Webhook
      -> POST /api/v1/analyses (202)
      -> AnalyzeRequest(alert: Alert)
      -> BackgroundTasks -> RCAService.analyze(alert)
      -> JsonReportRepository
      -> GET /api/v1/analyses/{analysis_id} -> RCAReport JSON
```

`GET /health` 是存活检查；`GET /ready` 校验证据和报告目录；`GET /metrics` 暴露请求数、分析数、失败数与耗时。三者不能混为一个接口。

## 终端与浏览器操作

不启动网络端口也可以先执行当天的 API 冒烟脚本；它会实际经过 FastAPI 路由和 Pydantic 校验：

```powershell
..\.venv\Scripts\python.exe .\day81_api_wrapper\smoke_api.py
```

先在 **PowerShell 终端** 启动服务：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
..\.venv\Scripts\python.exe -m uvicorn aiops_rca.api:app --reload --port 8012
```

保持这个终端不要关闭。然后在 **浏览器** 打开 [http://127.0.0.1:8012/docs](http://127.0.0.1:8012/docs)。先执行 `GET /health`，预期为：

```json
{"status":"ok","service":"aiops_rca_api"}
```

再展开 `POST /api/v1/analyses`，点击 `Try it out`，粘贴根 README 的完整告警 JSON，点击 `Execute`。预期响应 202；复制 `analysis_id` 到 `GET /api/v1/analyses/{analysis_id}`，最终报告中能看到 `evidence.logs.service_b.top_errors` 以及 `root_cause_hypothesis.service`。

也可以只用 **终端** 测试：

```powershell
..\.venv\Scripts\python.exe .\scripts\run_e2e.py --alert-id ALERT-071-002
```

## 验收

- `/health` 返回 200。
- `/ready` 和 `/metrics` 可用。
- 合法告警 POST 到 `/api/v1/analyses` 返回 202，随后可读取结构化报告。
- 缺失 `alert_id`、`starts_at` 等字段时返回 422。
- CLI 与 API 使用同一个 `RCAService`，不会产生两套评分逻辑。

## 面试复盘

API 是告警平台与诊断引擎之间的稳定契约。Prometheus Alertmanager 可以通过 Webhook 调用版本化分析接口；报告可以再被工单、企微或人工审批流程消费。API 层不应承担根因规则，否则命令行和 HTTP 调用会逐渐产生行为漂移。

## 限制与升级

当前后台任务仍运行在 API 进程内，没有认证、限流、消息队列或多租户隔离。生产上需增加 API key/OIDC、请求审计、持久任务队列、超时熔断和数据库/对象存储。
