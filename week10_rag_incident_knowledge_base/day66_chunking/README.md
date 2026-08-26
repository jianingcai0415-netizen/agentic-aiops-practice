# Day66 - 文本切分与 Metadata

## 今日目标

把第 65 天的标准故障案例切分成适合 RAG 检索的 chunk。

核心产物：

- `load_incidents()`：读取 Markdown 案例。
- `chunk_text()`：按 Markdown 二级标题切分正文。
- `incident_chunks.json`：保存带 metadata 的 chunk 列表。

## 为什么要 Chunk

长文档直接 embedding 会有两个问题：

1. 超过 Embedding 模型输入长度。
2. 多种语义混在一个向量里，导致语义稀释。

所以我们按语义边界切分，例如：

- Symptoms
- Metrics
- Logs
- Root Cause
- Mitigation

## Metadata 的作用

每个 chunk 都必须保留：

- `doc_id`
- `title`
- `services`
- `severity`
- `tags`
- `section`
- `source_file`

否则 chunk 被检索出来后，Agent 不知道它来自哪篇案例，也不知道属于哪个服务和故障类型。

## 运行命令

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day66_chunking\chunk_incidents.py