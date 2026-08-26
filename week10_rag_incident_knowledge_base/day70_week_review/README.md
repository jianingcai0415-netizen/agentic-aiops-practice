# Day70 - RAG 知识库周复盘

## 今日定位

第 70 天不是新增复杂算法，而是把第 64 到第 69 天的 RAG 能力整理成一份白盒化的项目说明和演示对照。它重点证明：AIOps Agent 不应该只依赖 LLM 的通用知识，而应该通过历史故障库进行检索增强。

注意：本目录的 `run_rag_demo.py` 当前不直接调用 LLM。它演示的是“有 RAG”和“无 RAG”的上下文差异，以及纯向量检索和混合检索的结果对比。真实 LLM 接入在第 68 天的 `rag_enhanced_agent.py` 中完成。

## 本周能力链路

```text
day64: 理解 RAG 与历史故障库的价值
day65: 建立结构化故障案例模板
day66: 将 Markdown 案例切分成带 metadata 的 chunk
day67: 使用真实 embedding 做向量检索
day68: 将 RAG 结果注入 Agent Prompt 并支持真实 LLM 调用
day69: 增加 service/tag 前置过滤，降低检索噪声
day70: 输出一周 README、样例和检索对照报告
```

## 核心文件

- `run_rag_demo.py`：一周 RAG 演示脚本。
- `examples/01_db_timeout_alert.json`：数据库超时/级联故障样例。
- `examples/02_cache_breakdown_alert.json`：缓存击穿/连接池耗尽样例。
- `reports/*_rag_demo_report.json`：运行后生成的检索对照报告。

## 运行命令

从项目主目录运行数据库超时样例：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day70_week_review\run_rag_demo.py --case .\week10_rag_incident_knowledge_base\day70_week_review\examples\01_db_timeout_alert.json --top-k 3
```

运行缓存击穿样例：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day70_week_review\run_rag_demo.py --case .\week10_rag_incident_knowledge_base\day70_week_review\examples\02_cache_breakdown_alert.json --top-k 3
```

如果历史案例或 chunk 更新过，带上重建索引：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day70_week_review\run_rag_demo.py --case .\week10_rag_incident_knowledge_base\day70_week_review\examples\01_db_timeout_alert.json --top-k 3 --rebuild-index
```

## 输出怎么看

报告里最重要的是四块：

- `without_rag_agent`：没有历史案例时，Agent 只能给出通用建议。
- `retrieval_comparison.pure_vector_top_k`：只靠向量相似度的召回结果。
- `retrieval_comparison.hybrid_top_k`：加入服务和标签过滤后的召回结果。
- `with_rag_agent.similar_incidents`：最终准备注入 Prompt 的历史参考案例。

如果 `hybrid_top_k` 里的结果集中在正确服务和正确故障域，说明第 69 天的 metadata 过滤有效。

## 文档契约

RAG 案例库中的 Markdown 应尽量保持固定结构：

```text
标题
症状
指标
日志
根因
修复步骤
```

同时在 metadata 中保留：

- `services`：相关服务，例如 `service_a`, `service_b`, `mysql_inventory`。
- `tags`：故障域标签，例如 `database`, `timeout`, `cache`, `connection_pool`。
- `severity`：故障级别。
- `doc_id`：历史案例主键。

这些字段是 Agent 后续做混合检索、引用证据和生成 RCA 报告的基础契约。

## 面试复盘

RAG 在 AIOps Agent 中的价值不是“让模型知道更多百科知识”，而是把公司内部已验证的历史故障经验注入当前诊断流程。

一套合格的 RAG 排障链路应该遵循：

```text
实时告警
-> 实时 metrics/logs/traces/deployments 取证
-> 构造高信息密度 query
-> service/tag 前置过滤
-> vector search 召回相似案例
-> 将历史案例作为参考注入 Prompt
-> LLM 生成可引用、可审计的 RCA 报告
```

第 70 天要能讲清楚：没有 RAG 的 Agent 容易输出泛泛建议；有 RAG 的 Agent 能引用历史案卷，复用已经验证过的排障 SOP，并降低幻觉。
