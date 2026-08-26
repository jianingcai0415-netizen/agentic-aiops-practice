# Day 79：配置管理与启动期校验

## 学习目标

将数据路径、时间窗口、异常阈值和日志 Top N 从代码中移到环境变量。第 78 天划分了目录边界；今天划分“可变运行策略”和“稳定业务逻辑”的边界。

## 核心理论

配置即代码（Configuration as Code）要求部署环境可改变参数，但不修改源码。例如开发环境可以用本地 `data/`，生产环境可以挂载只读证据快照；延迟阈值可按服务 SLO 调整。配置必须在启动阶段校验，否则 `AIOPS_LOGS_WINDOW_MINUTES=0` 可能导致无意义时间窗，产生看似正常但实际失真的 RCA。

`Settings.from_env()` 校验：正整数窗口、正延迟阈值、`(0,1]` 范围内的错误率阈值、可访问的数据目录及六份必需 JSON。`Settings` 只保存配置，不混入 RCA 判断。

## 文件流

```text
PowerShell environment / docker-compose.yml
              -> Settings.from_env()
              -> Settings.validate_data_source()
              -> RCAService / FastAPI app factory
```

关键文件是 `aiops_rca/config.py`、`.env.example` 和 `docker-compose.yml`。`.env.example` 是字段说明，不应存放真实 token、生产 URL 或密码。

## 终端操作

先查看经过类型校验后的运行配置快照。脚本读取的是真实 `Settings`，不是 README 中手写的示例：

```powershell
..\.venv\Scripts\python.exe .\day79_config_management\show_config.py
```

以下命令在 **PowerShell 终端**：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
$env:AIOPS_ERROR_RATE_THRESHOLD = "0.20"
$env:AIOPS_MAX_TOP_ERRORS = "3"
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-001
Remove-Item Env:AIOPS_ERROR_RATE_THRESHOLD
Remove-Item Env:AIOPS_MAX_TOP_ERRORS
```

用无效窗口验证“尽早失败”：

```powershell
$env:AIOPS_METRICS_WINDOW_MINUTES = "0"
..\.venv\Scripts\python.exe .\run_demo.py
Remove-Item Env:AIOPS_METRICS_WINDOW_MINUTES
```

预期第二段命令明确报出 `AIOPS_METRICS_WINDOW_MINUTES must be greater than zero`，而不是输出错误的报告。浏览器不参与本日操作。

## 验收

- 修改阈值或路径无需编辑 `agent/`、`tools/`、`api/` 的业务代码。
- 非法环境变量能抛出 `ConfigurationError`。
- `.env.example` 仅包含非敏感默认值。

## 面试复盘

配置与代码分离的收益是：同一镜像可在多环境运行；参数变更可审计；业务逻辑不因环境差异分叉。AIOps 中尤其重要，因为窗口、Top N 和告警阈值直接影响误报、漏报与 LLM 上下文长度。

## 限制与升级

当前使用环境变量和 dataclass，适合 Demo。生产可接入 Pydantic Settings、Kubernetes ConfigMap/Secret、配置版本审计和按服务维度的 SLO 策略。
