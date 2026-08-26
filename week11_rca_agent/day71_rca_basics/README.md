# Day 71：RCA 基础与报告契约

## 今日目标

第 71 天先解决“系统究竟要输出什么”这个问题。RCA 不是把异常指标换一种说法，而是提出可验证的根因假设，并说明证据、置信度、影响和建议动作。今天的代码为后续规则、拓扑和多源证据定义稳定的数据契约。

## 核心理论

相关性不等于因果。`service_a` 的 P95 延迟升高只说明症状发生在 A 的入口，不代表 A 的代码就是根因。A 可能把 4.8 秒中的 4.7 秒都花在等待下游 `service_b`。只有结合调用拓扑、下游指标和错误日志，才能区分“受害者”和“故障源”。

一个可审计 RCA 报告至少包含：

- `root_cause_hypothesis`：当前最可信的根因假设。
- `suspected_root_causes`：保留多个候选，而不是过早收敛。
- `evidence`：结论引用的事实，不是模型编造的解释。
- `confidence`：候选排序依据，当前项目中是规则分数。
- `actions`：下一步检查或缓解动作，默认需要人工确认。

## 对应代码

- `rca_core/schema.py`：`validate_alert()` 检查必填字段、数值类型和 ISO 时间；`validate_report()` 检查最终报告字段。
- `demo_contract.py`：读取样例告警，展示规范化后的输入契约和报告字段模板。
- `tests/test_schema.py`：验证合法输入和缺少字段时的失败行为。

数据流：

```text
原始 dict -> validate_alert -> 规范化 alert -> 后续 evidence/rules/report
```

## 运行方式

在 PowerShell 中进入第 11 周目录：

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day71_rca_basics.demo_contract
```

只运行今天的测试：

```powershell
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_schema.py -q -p no:cacheprovider
```

验收时应看到规范化 Alert JSON；故意删除 `service` 或把 `current_value` 改成非数字，`validate_alert()` 应给出明确错误，而不是让故障在后续流程中才爆炸。

## 面试复盘

问题：为什么不能只凭一个异常指标判断根因？

回答：指标只能确认症状发生的时间和位置，无法证明因果。微服务存在依赖传播，上游延迟可能来自下游阻塞。我的流程会同时检查拓扑、下游黄金指标、错误日志和最近变更，并要求每个候选根因引用具体证据。

## 今日边界

Schema 只保证数据格式可靠，不保证数据内容真实；真实性仍由 Prometheus、日志平台、Trace 和发布系统提供。置信度也不是统计概率，后续规则只把它作为可解释排序分数。
