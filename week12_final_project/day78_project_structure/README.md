# Day 78：项目结构整理与模块边界

## 学习目标

将第 11 周“一个脚本中完成读取、推理、输出”的原型拆分成面向工程协作的包结构。上一周解决的是 RCA 如何判断；今天解决的是代码应由谁负责、未来如何安全替换数据源。

## 核心理论

高内聚低耦合不是把文件拆得越多越好，而是每一层只承担一种变化原因。Prometheus 查询方式变化，只应影响 `tools/metrics.py`；评分规则变化，只应影响 `agent/rules.py`；API 版本变化，只应影响 `api/`。这叫关注点分离，也是未来把 local JSON 替换为真实 observability stack 时不破坏 RCA 逻辑的关键。

## 文件流与职责

```text
run_demo.py / POST /api/v1/analyses
          -> agent/RCAService
          -> agent/EvidenceOrchestrator -> tools/*.py -> data/*.json
          -> agent/RuleEvaluator
          -> repositories/JsonReportRepository -> reports/*.json
          -> GET /api/v1/analyses/{analysis_id}
```

- `tools/`：读取和归一化事实，不做根因结论。
- `agent/`：固定 SOP 取证和候选根因评分，不直接读取文件。
- `api/`：把 HTTP JSON 转为 Pydantic 模型，再调用服务层。
- `repositories/`：用临时文件 + replace 原子持久化报告。
- `observability/`：统一 JSON 日志、request_id 和 Prometheus 指标。
- `models.py`：上下游的 JSON 契约，避免字典字段到处手写。
- `config.py`：路径、窗口、阈值等运行参数。

## 终端操作

先运行当天的结构验收脚本，它会检查 API、Agent、Tools、配置和模型边界是否齐全：

```powershell
..\.venv\Scripts\python.exe .\day78_project_structure\inspect_structure.py
```

在 **PowerShell 终端**：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
Get-ChildItem .\aiops_rca
Get-ChildItem .\aiops_rca\tools
..\.venv\Scripts\python.exe .\run_demo.py --alert-id ALERT-071-002
```

不需要浏览器。最后一条会输出 `service_b` 为优先排查对象，因为该服务既有错误日志又有临近告警的发布记录，且位于 `service_a` 下游。

## 验收

- 读取 JSON 的代码只位于 `aiops_rca/tools/`。
- `RCAService.analyze()` 是 CLI 与 API 共用的唯一分析入口。
- `aiops_rca/api/` 不包含评分规则和文件读取。

## 面试复盘

“为什么不把工具函数直接写进 Agent？”回答：工具层表示外部事实源，Agent 层表示排障决策流程。分开后，可以用稳定的工具返回 JSON 来测试 Agent，也可以无风险替换 Prometheus、Loki、CMDB 等实现；否则真实基础设施的变化会渗透进所有推理代码。

## 限制与升级

当前适配器只读本地 JSON。生产版本应让每个 Tool 实现相同的返回结构，并在网络调用处添加超时、重试、权限控制与观测日志。
