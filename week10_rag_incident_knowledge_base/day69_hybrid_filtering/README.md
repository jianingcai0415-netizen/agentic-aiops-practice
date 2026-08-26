# Day69 - 服务与标签过滤的混合检索

## 今日定位

第 69 天是在第 67 天纯向量检索的基础上增加一层硬性过滤。纯向量检索只看语义相似度，容易把“数据库超时”和“第三方支付网关超时”混在一起；混合检索先按 `service` 和 `tags` 缩小候选集，再做向量排序。

核心流水线：

```text
当前告警 query
-> 读取 day67 的 vector_index.json
-> 按 services/tags 做 metadata pre-filter
-> 在过滤后的候选 chunk 中计算 cosine similarity
-> 返回 Top K
```

## 核心文件

- `hybrid_search.py`：混合检索脚本。
- `filtered_search_results.json`：最近一次带过滤条件的检索结果。

## 运行命令

从项目主目录运行：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day69_hybrid_filtering\hybrid_search.py --query "service_a 调用 service_b 发生 database timeout，p95 latency 升高" --service service_a --service service_b --tag database --tag timeout --top-k 3
```

如果案例库或 chunk 更新过，需要重建 day67 索引：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day69_hybrid_filtering\hybrid_search.py --query "service_a 调用 service_b 发生 database timeout，p95 latency 升高" --service service_a --service service_b --tag database --tag timeout --top-k 3 --rebuild-index
```

多个 `--service` 和 `--tag` 可以重复传入：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day69_hybrid_filtering\hybrid_search.py --query "redis cache miss 导致 mysql connection pool exhausted" --service service_b --service mysql_inventory --tag cache --tag mysql --tag connection_pool --tag-mode any --top-k 3
```

## `tag-mode` 怎么理解

- `any`：命中任意一个 tag 就保留，召回更宽，适合第一次粗查。
- `all`：必须同时包含所有 tag，过滤更严，适合 Agent 已经很确定故障域时使用。

## 输出怎么看

重点看两个部分：

- `candidate_counts.total_chunks`：原始向量索引里一共有多少 chunk。
- `candidate_counts.after_metadata_filter`：经过服务和标签过滤后还剩多少 chunk。

如果过滤前有几十个 chunk，过滤后只剩几个，说明 metadata 起到了“硬边界降噪”的作用。随后再看 `results[].score` 和 `results[].metadata`，确认召回结果是否来自正确服务和正确故障域。

## 和 Day67 的区别

第 67 天是纯向量检索：召回能力强，但可能跨服务、跨故障域误召回。

第 69 天是混合检索：先用 `service` 和 `tags` 做确定性过滤，再用 embedding 做语义排序。它牺牲了一点召回宽度，换来了更高的 Precision，更适合生产环境中的 AIOps Agent。

## 面试复盘

在 AIOps 里，数据质量往往比模型更重要。更强的模型如果拿到错误上下文，也会生成错误 RCA。第 69 天的关键价值是把 RAG 从“语义相似”升级为“在正确服务和故障域内的语义相似”，这能显著压制跨域幻觉。
