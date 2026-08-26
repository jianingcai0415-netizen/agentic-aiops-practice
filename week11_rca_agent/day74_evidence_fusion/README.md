# Day 74：多源证据融合

## 今日目标

实现 `collect_evidence(alert)`，把 Metrics、Logs、Deployments、Topology 和历史案例转换为统一、可引用的 evidence item。后续规则和报告只依赖统一格式，不需要了解数据来自 JSON、Prometheus 还是日志平台。

## 为什么统一格式

不同系统返回的数据形态完全不同：Prometheus 是时间序列，日志平台是 JSON 文档，CI/CD 是发布事件，拓扑是图结构。若规则直接解析每个原始响应，模块会高度耦合，任何数据源变化都可能破坏整个 Agent。

统一后的证据至少包含：

- `evidence_id`：报告引用的稳定主键。
- `source`：metrics、logs、deployment、topology 或 history。
- `service`：空间锚点。
- `summary`：供人和 LLM 快速理解的摘要。
- `details`：保留可审计的原始字段。

告警时间决定查询窗口：指标和日志通常查看前 10 分钟到后 5 分钟，发布记录向前拉长 24 小时，以覆盖内存泄漏等具有潜伏期的变更故障。

## 对应代码

- `rca_core/evidence.py`：时间窗口、日志 Top N、发布时差、历史案例筛选和 evidence item 组装。
- `demo_evidence.py`：输出各来源证据数量和摘要。
- `tests/test_evidence.py`：验证核心来源齐全、ID 唯一、字段结构稳定。

## 运行方式

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day74_evidence_fusion.demo_evidence --alert-id ALERT-071-002
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_evidence.py -q -p no:cacheprovider
```

验收重点不是输出越多越好，而是 evidence item 数量受控、来源明确、可以通过 `evidence_id` 被规则和报告精确引用。

## 面试复盘

问题：证据格式统一有什么好处？

回答：它形成稳定的数据契约，让采集层和推理层解耦。查询 Prometheus 或本地 JSON 只是 Adapter 的实现差异，规则引擎始终消费相同 evidence schema。统一 ID 还支持审计、去重、缓存和在 Agent 报告中建立可追溯引用。

## 生产边界

生产实现还需要处理数据源超时、部分失败、时钟偏差和权限问题。单个来源失败时，应把 `status=no_data` 作为观察结果返回，而不是让整个 Agent 崩溃或伪造空结论。
