# Day63 - Week09 Tool Calling AIOps Agent 复盘

## 1. 项目定位

本周项目将 Week08 的“LLM 告警总结助手”升级为一个简化版 AIOps Agent。

Week08 的模式是：

```text
alert + metrics + logs -> LLM -> report
```

Week09 的模式是：

```text
alert
-> query_dependencies
-> query_metrics
-> query_deployments
-> query_logs
-> evidence_chain
-> LLM / template
-> RCA report
```

核心变化是：大模型不再凭空总结，而是基于工具收集到的结构化证据进行 RCA。

## 2. 工具注册表

工具列表代表 Agent 的物理操作权限池，也就是它能感知系统的边界。

| 工具 | 输入 | 输出 | 作用 |
|---|---|---|---|
| `query_dependencies` | `service` | upstream / downstream / blast_radius | 查服务拓扑，判断上下游关系 |
| `query_metrics` | `service, start, end` | qps / error_rate / latency 摘要 | 判断服务是否真的受损 |
| `query_deployments` | `service, start, end` | version / commit / deploy time | 判断是否和近期发布相关 |
| `query_logs` | `service, start, end, keyword` | Top N error + sample log | 提取微观错误证据 |

这些工具共同构成 Agent 的数据契约。每个工具都返回结构化 JSON，便于后续编排、审计和 LLM 总结。

## 3. 固定流程 Agent

本周采用固定流程，而不是完全自主 ReAct。

```mermaid
flowchart TD
    A[alert.json] --> B[query_dependencies]
    B --> C[确定候选服务]
    C --> D[query_metrics]
    C --> E[query_deployments]
    C --> F[query_logs]
    D --> G[evidence_chain]
    E --> G
    F --> G
    G --> H[LLM / template 总结]
    H --> I[RCA report]
```

固定流程的优势：

- 控制流在 Python 手里，不会出现无限工具调用。
- 每一步都有结构化 JSON 输出，方便审计。
- LLM 只做总结和归纳，不负责盲目查数据。
- 适合 AIOps 生产环境的稳定性要求。

## 4. 输入输出对比

输入告警很小：

```json
{
  "alert_name": "HighLatencyAndErrorRate",
  "service": "service_a",
  "starts_at": "2026-08-22T10:00:00+08:00",
  "metric": "p95_latency_seconds",
  "value": 3.4,
  "threshold": 1.0
}
```

Agent 会扩展出完整证据链：

```json
{
  "candidate_services": ["service_a", "service_b", "payment_service"],
  "evidence": {
    "topology": {},
    "metrics": {},
    "deployments": {},
    "logs": {}
  }
}
```

最终输出 RCA 报告：

```json
{
  "suspected_service": "service_b",
  "root_cause_hypothesis": "service_b recent deployment is correlated with inventory database timeout.",
  "evidence": [
    "service_a depends on service_b",
    "service_b error_rate and p95 latency exceeded thresholds",
    "service_b was deployed 5 minutes before alert",
    "service_b logs show inventory_db_timeout"
  ],
  "safe_to_auto_recover": false
}
```

这就是输入输出的信息熵变化：一个很薄的告警，被 Agent 扩展成带有拓扑、指标、发布和日志证据的诊断报告。

## 5. 两个演示样例

### Case 1: service_a 高延迟

入口告警是 `service_a`。

预期排查链路：

```text
service_a alert
-> query_dependencies(service_a)
-> 发现 service_a 依赖 service_b
-> query_metrics(service_b)
-> query_deployments(service_b)
-> query_logs(service_b)
-> 定位 service_b 更像根因
```

这个样例体现：告警服务不一定是根因服务。

### Case 2: service_b 直接错误率升高

入口告警是 `service_b`。

预期排查链路：

```text
service_b alert
-> query_dependencies(service_b)
-> 发现 service_b 依赖 mysql_inventory
-> query_metrics(service_b)
-> query_deployments(service_b)
-> query_logs(service_b)
-> 结合发布和日志判断根因
```

这个样例体现：直接故障服务也要继续查下游。

## 6. 运行命令

先用模板模式跑通，不调用真实 LLM：

```powershell
.\.venv\Scripts\python.exe .\week09_agent_tool_calling\day63_week_review\run_day63_demo.py --provider template
```

输出目录：

```text
week09_agent_tool_calling/day63_week_review/reports/
```

如果要使用 DeepSeek 这类 OpenAI-Compatible 模型：

```powershell
$env:DEEPSEEK_API_KEY="你的key"
```

```powershell
.\.venv\Scripts\python.exe .\week09_agent_tool_calling\day63_week_review\run_day63_demo.py --provider openai-compatible --api-key-env DEEPSEEK_API_KEY --base-url "https://api.deepseek.com" --model "deepseek-v4-flash" --max-tokens 2500
```

## 7. 可审计性

Agent 的输出不能只有一句“我认为是 service_b 的问题”。

必须保留：

```text
调用了什么工具
查了哪些服务
每个工具返回了什么 JSON
最终结论引用了哪些证据
```

这就是 Agent 的 Audit Trail。在 Day62 的最终报告中，`evidence_chain` 就是审计轨迹。

## 8. 3 分钟面试表达

> 这个项目把传统 LLM 告警总结升级成了一个固定流程 AIOps Agent。系统收到 Prometheus 告警后，不让大模型凭空猜测，而是由 Python 按固定顺序调用四类工具：先查拓扑，确定上下游和爆炸半径；再查指标，确认 QPS、错误率和 P95 延迟；接着查发布记录，判断是否有近期变更；最后查日志 Top N，提取具体错误堆栈。四类工具返回的结构化 JSON 被组装成 evidence_chain，再交给 LLM 或模板生成 RCA 报告。

> 这种设计的核心优势是白盒、可审计、可收敛。控制流在 Python 手里，避免自主 Agent 死循环；大模型只负责基于证据做归纳，而不是盲目采集事实。这是从 LLM Summarizer 走向 Agentic AIOps 的稳定过渡方案。

## 9. 本周复盘

Week09 完成了一个最小可用的 AIOps 工具调用 Agent：

- Day57：定义 Agent 流程和 Tool Schema。
- Day58：实现指标查询工具。
- Day59：实现日志查询工具。
- Day60：实现发布记录查询工具。
- Day61：实现服务依赖查询工具。
- Day62：实现固定流程 Agent。
- Day63：整理工具列表、样例告警、流程图和 RCA 演示。

## 10. 后续方向

- 接入真实 Prometheus HTTP API。
- 接入真实 JSONL 日志或 Elasticsearch。
- 接入真实 CI/CD 发布记录。
- 让 Agent 根据工具返回结果选择下一步，而不是完全固定流程。
- 引入历史故障案例 RAG，辅助 RCA。
