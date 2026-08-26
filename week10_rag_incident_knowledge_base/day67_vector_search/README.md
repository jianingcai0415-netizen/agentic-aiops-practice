# Day67 - 真实向量检索底座

## 今日定位

第 67 天的目标是把第 66 天生成的故障案例 chunk，转换成可检索的向量索引。它是 Agentic AIOps RAG 模块的第一版“长期记忆”：当当前告警包含 `database timeout`、`p95 latency`、`service_b` 这类症状时，系统可以从历史故障库中召回最相似的案例片段。

本目录实现的是纯向量检索：

```text
day65 结构化故障案例 Markdown
-> day66 chunk_incidents.py 切分并保留 metadata
-> day67 vector_search.py 生成 embedding
-> 计算 cosine similarity
-> 返回 Top K 相似历史案例
```

## 核心文件

- `vector_search.py`：向量索引构建与检索脚本。
- `vector_index.json`：保存 chunk 文本、metadata 和 embedding 的本地索引。
- `search_results.json`：最近一次检索输出。

## 运行前置

先确保第 66 天已经生成 chunk：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day66_chunking\chunk_incidents.py
```

如果第一次运行或案例库有更新，重建向量索引：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day67_vector_search\vector_search.py --query "service_a 调用 service_b 发生 database timeout，p95 latency 升高" --top-k 3 --rebuild
```

后续只查询，不重建索引：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day67_vector_search\vector_search.py --query "redis cache miss 导致 mysql connection pool exhausted" --top-k 3
```

## 输出怎么看

重点看 `results` 中的字段：

- `rank`：召回排序，1 表示最相似。
- `score`：余弦相似度分数，越接近 1 代表语义越接近。
- `chunk_id`：来自哪篇案例的哪个切片，例如 `INC-102::Logs::1`。
- `metadata`：保留原始文档的标题、服务、标签、章节等上下文。
- `text`：被召回的历史案例片段。

## 工程理解

向量检索解决的是关键词检索的“词汇鸿沟”。例如当前告警写的是“数据库连接超时”，历史案例写的是 `DB timeout`，关键词检索可能匹配不到，但 embedding 会把二者映射到相近的语义空间。

这里使用 `sentence-transformers` 的 `paraphrase-multilingual-MiniLM-L12-v2` 模型生成真实 embedding。代码中会先对向量做 L2 归一化，因此后续的矩阵点积就等价于余弦相似度。

## 面试复盘

第 67 天要讲清楚三件事：

1. Embedding 是把文本变成高维向量，让语义相似度变成数学距离。
2. Top K 检索是为了控制 LLM 上下文成本，只把最相关的历史经验注入 Prompt。
3. 纯向量检索有召回能力，但缺少硬边界，后续第 69 天需要用服务和标签做前置过滤来降噪。
