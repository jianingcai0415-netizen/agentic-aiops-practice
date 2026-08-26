# Day 83：端到端脚本与可复现 Demo

## 学习目标

提供陌生人一条命令即可验证的项目路径。单元测试证明模块局部正确；端到端脚本证明“数据读取 -> API 契约 -> RCA 报告落盘”整条链路未断。

## 核心理论

`scripts/run_e2e.py` 不依赖浏览器，也不要求用户提前启动服务。它选择空闲端口，启动真实 Uvicorn 子进程，轮询 `GET /ready`，提交 `POST /api/v1/analyses`，再轮询报告 GET 接口。请求经过真实 TCP、ASGI、Pydantic、后台任务、服务层、工具适配器、规则评分和持久化仓库。

根目录的 `run_demo.py` 是稳定 CLI：从 `data/alerts.json` 选中一条告警，调用 `RCAService` 并保存报告。`scripts/run_demo.ps1` 则把 CLI 与 API e2e 串起来，方便 Windows 演示。

## 文件流

```text
run_demo.py -> RCAService -> reports/<alert>_final_report.json
scripts/run_e2e.py -> Uvicorn/TCP -> /ready -> POST 202 -> GET report -> reports/api_e2e_report.json
scripts/run_demo.ps1 -> 依次调用以上两个入口
```

## 终端操作

当天入口通过子进程调用项目唯一的 E2E 实现，避免日目录和 `scripts/` 目录各维护一套不同逻辑：

```powershell
..\.venv\Scripts\python.exe .\day83_e2e_script\run_day83_e2e.py --alert-id ALERT-071-002
```

以下全在 **PowerShell 终端**。不需要浏览器：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-002
..\.venv\Scripts\python.exe .\scripts\run_e2e.py --alert-id ALERT-071-002
.\scripts\run_demo.ps1 -AlertId ALERT-071-003
```

预期 e2e 输出：

```text
GET /ready returned 200
POST /api/v1/analyses returned 202
GET /api/v1/analyses/{analysis_id} returned 200
Saved API e2e report: ...\reports\api_e2e_report.json
```

第二条报告中的 `root_cause_hypothesis.service` 对 `ALERT-071-002` 应为 `service_b`。你可在 VS Code 打开生成 JSON 检查 `evidence` 是否含 metrics、logs、deployments、topology、similar_cases 与 windows。

## 验收

- 从新 PowerShell 会话可运行 CLI。
- e2e 不要求手工启动服务。
- 生成报告是合法 UTF-8 JSON，包含完整证据链。
- 运行脚本失败时会有非零退出码，便于 CI/CD 拦截。
- 成功运行会清理临时服务日志；失败时保留日志用于诊断。

## 面试复盘

“为什么保留 CLI 和 API 两个入口？”CLI 适合本地排障、CI Job 和快速项目 Demo；API 适合 Alertmanager Webhook 与平台集成。两者都委托给 `RCAService`，所以只维护一套 RCA 业务语义。

## 限制与升级

当前 E2E 验证本机 TCP 与真实 Uvicorn，但不覆盖 Docker DNS、反向代理、鉴权、TLS 或 Kubernetes。生产流水线还应在 Compose/Kubernetes 环境运行黑盒 smoke test，并将样例报告作为回归基线。
