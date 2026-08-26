# Day65 - 故障案例格式设计

## 1. 今日目标

第 65 天的核心不是做检索，而是把历史故障案例整理成适合 RAG 的标准数据契约。

后续第 66 天要做 chunk，第 67 天要做检索。如果案例格式混乱，Embedding 会被噪音稀释，检索质量会很差。

## 2. 标准案例 Schema

每个案例必须包含：

- `title`：组件 + 故障动作 + 业务结果。
- `Symptoms`：用户、上游服务或告警看到的现象。
- `Metrics`：Prometheus 黄金指标快照，如延迟、错误率、QPS、CPU、内存。
- `Logs`：代表性错误日志或堆栈指纹。
- `Root Cause`：真实根因。
- `Mitigation`：原子化、可执行的修复步骤。

## 3. 为什么要结构化

RAG 依赖向量检索。向量检索不是魔法，它需要稳定、高信噪比的文本。

案例结构越统一，当前告警和历史案例的语义空间越容易对齐：

```text
当前 alert.json 的 metric  -> 历史案例 Metrics
当前 query_logs 的 error   -> 历史案例 Logs
当前 Agent 诊断目标       -> 历史案例 Root Cause / Mitigation
```

## 4. 对 RAG 最有价值的案例

真正有价值的案例不是越多越好，而是要满足：

- 信噪比高：少废话，多指标、多日志、多定论。
- 根因互斥：每个案例代表一种独特故障拓扑。
- 动作明确：修复步骤必须能指导人或 Agent 下一步操作。

## 5. 今日验收

运行：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day65_incident_template\validate_incident_cases.py
```

期望看到：

- `case_count` 为 5。
- `valid_count` 为 5。
- `invalid_cases` 为空列表。

## 6. 面试表达

不能直接把十万份历史工单丢进向量库。低质量工单会造成知识污染，导致召回结果混乱。

RAG 案例库应该先做清洗、去重、结构化和标签化。大模型不是替代数据治理，而是放大数据治理的收益。
