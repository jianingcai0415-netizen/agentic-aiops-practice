# Day 75：可审计 RCA 报告

## 今日目标

把候选根因和证据包组织成机器可读、人类可复核的结构化报告。报告不是“写得像专家”的散文，而是一份能被 API、工单系统和后续 Agent 状态机稳定消费的数据契约。

## 报告字段

- `severity`：沿用告警级别，用于处置优先级。
- `root_cause_hypothesis`：首位候选的服务、摘要和分数。
- `suspected_root_causes`：保留备选假设，避免过早唯一化。
- `evidence`：完整证据包和每个候选的 `evidence_ids`。
- `actions`：按证据生成的检查、回滚准备或缓解建议。
- `limitations`：明确本地数据、规则分数和人工确认边界。

可解释性的最低要求是：报告中的每个候选引用的 ID，都能在 evidence items 中找到。这样面试官或值班 SRE 可以从结论反向定位到具体指标、日志或发布记录。

## 对应代码

- `rca_core/reporting.py`：`build_report()` 校验引用、生成摘要、建议和限制说明。
- `demo_report.py`：生成并展示一个完整报告。
- `tests/test_reporting.py`：验证所有引用都真实存在，防止“有结论、无证据”。

## 运行方式

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day75_rca_report.demo_report --alert-id ALERT-071-001
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_reporting.py -q -p no:cacheprovider
```

检查输出时，应从首位候选的 `evidence_ids` 回到 `evidence.items`，确认每一项都存在，并且 actions 与命中的证据类型一致。

## 如何降低 LLM 幻觉

即使未来增加 LLM，总结层也必须只能访问已经收集的 evidence；输出应通过 JSON Schema 校验；根因字段必须附带 evidence IDs；证据不足时输出 `insufficient_evidence`，不能补写不存在的服务、IP 或堆栈。高风险动作必须经过白名单和人工审批。

## 面试复盘

问题：为什么保留多个候选而不是只输出一个答案？

回答：真实故障往往证据不完整，唯一结论会制造虚假确定性。保留排序候选可以向人类展示替代假设，并允许后续 Agent 根据新增 Trace 或日志继续更新置信度，这比一次性“猜根因”更符合可靠性工程。
