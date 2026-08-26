# Week 10: RAG 历史故障知识库

## 本周目标

把标准化 Postmortem/Runbook 文档切分为带 Metadata 的 Chunk，通过真实 Embedding 完成向量检索，并使用服务与故障域标签做前置过滤，再将相似案例注入 RCA Prompt。

## 检索流水线

```text
历史故障 Markdown
-> Schema 校验
-> 语义 Chunk + Metadata
-> Embedding / Vector Index
-> service + fault_domain pre-filter
-> cosine Top K
-> similar_incidents
-> Prompt context isolation
```

## 每日入口

| 天数 | 目录 | 重点 |
| --- | --- | --- |
| Day64 | `day64_rag_basics/` | Embedding、召回、重排、上下文注入 |
| Day65 | `day65_incident_template/` | 六维案例 Schema 与缺失字段校验 |
| Day66 | `day66_chunking/` | 语义边界、Overlap、Metadata |
| Day67 | `day67_vector_search/` | 真实向量索引与关键词降级 |
| Day68 | `day68_rag_agent/` | 延迟检索、LLM 接入、历史/当前隔离 |
| Day69 | `day69_hybrid_filtering/` | Metadata 前置过滤与降噪 |
| Day70 | `day70_week_review/` | A/B 演示和项目总结 |

## 实习重点

RAG 的价值不是让模型记住更多文本，而是提供可更新、可过滤、可引用的企业私有知识。向量检索解决语义召回，关键词检索负责错误码和 Trace ID 精确命中，Metadata 负责硬边界；生产环境通常组合三者并增加 Rerank。
