# Day 80：pytest 单元测试与证据契约

## 学习目标

为最容易造成错误诊断的边界建立自动回归保护：配置解析、指标阈值、日志 Top N 聚合、发布时间关联、拓扑遍历、历史案例过滤与 RCA 报告。前面的异常检测和日志课程强调“数据是事实”；本日强调“事实到结论的转换也必须可验证”。

## 核心理论

最值得测试的不是 Python 语法，而是工程决策：时间窗边界是否漏掉错误日志、同一错误签名是否正确聚合、服务依赖是否重复遍历、发布是否真的早于告警、报告是否保留证据和 Human-in-the-loop 限制。对于 AIOps，测试失败意味着可能把受害者服务错误地标成根因。

## 文件流

```text
tests/test_config.py  -> Settings
tests/test_tools.py   -> JsonEvidenceStore + 五个工具适配器
tests/test_service.py -> RCAService + RuleEvaluator + RCAReport
tests/test_repository.py    -> 报告原子写入、读取与列表
tests/test_observability.py -> JSON 日志、request_id、Prometheus 指标
tests/test_api.py     -> TestClient + /health + /ready + /metrics + 版本化 API
tests/test_e2e.py     -> scripts/run_e2e.py -> 真实 Uvicorn + TCP
```

## 终端操作

当天入口脚本会使用当前虚拟环境启动完整 pytest 回归套件，并原样返回 pytest 的退出码：

```powershell
..\.venv\Scripts\python.exe .\day80_unit_tests\run_unit_tests.py
```

所有命令在 **PowerShell 终端**：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
..\.venv\Scripts\python.exe -m pytest .\tests -q -p no:cacheprovider
..\.venv\Scripts\python.exe -m pytest .\tests\test_tools.py -q -p no:cacheprovider
..\.venv\Scripts\python.exe -m pytest .\tests\test_api.py -q -p no:cacheprovider
```

预期所有测试通过。`test_api.py` 使用 `FastAPI TestClient` 快速验证路由和 Pydantic 契约；`test_e2e.py` 则启动真实 Uvicorn 子进程，经空闲 TCP 端口验证完整 HTTP 生命周期。两者覆盖的风险不同，不能互相替代。

## 验收

- 当前 35 个测试覆盖配置、5 类工具、重试降级、持久化、服务层、可观测性、API 和真实进程 E2E。
- 测试验证输出行为而非 mock 的调用次数。
- `-p no:cacheprovider` 避免在 GitHub 提交中产生 pytest 缓存。

## 面试复盘

“AIOps 最该测什么？”回答：数据边界和决策边界。模型或规则本身未必给绝对真相，但工具是否查错时间、漏掉错误、混淆上下游是确定可测的；这些基础错误会直接放大成错误 RCA。

## 限制与升级

本周的本地 JSON 使测试完全确定。接真实 Prometheus、Loki、CI/CD 后，应增加契约测试、模拟超时、异常响应和集成环境冒烟测试，但仍保留这套快速单元测试。
