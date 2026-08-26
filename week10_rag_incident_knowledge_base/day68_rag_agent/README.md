# Day68 - 把 RAG 接入 Agent

## 今日目标

第 68 天的正确数据流是：

```text
alert.json
-> day62 固定流程 Agent 收集当前证据
-> 用当前 metrics/logs/deployments/topology 构造 RAG query
-> day67 向量检索召回相似历史案例
-> 把当前证据和历史案例一起拼进 Prompt
-> 调用 LLM 生成最终 RCA 报告
-> 报告中保留 similar_incidents 字段
```

## 为什么 Prompt 有用

Prompt 不是最终结果，它是发给 LLM 的输入。

如果代码只生成 `day68_prompt_preview.txt`，却没有调用模型，那只是“调试 Prompt”，不算真正接入 LLM。

本目录中的 `rag_enhanced_agent.py` 支持两种模式：

- `template`：不调用 LLM，只验证工具链和 RAG 检索流程。
- `openai-compatible`：真实调用 OpenAI/DeepSeek 等兼容 Chat Completions 的模型。

## 运行前置步骤

先确保 day66 和 day67 的数据已经生成：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day66_chunking\chunk_incidents.py
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day67_vector_search\vector_search.py --query "延迟升高 connection timeout" --top-k 3 --rebuild
```

## 本地流程验证

不调用 LLM，只确认流程能跑通：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day68_rag_agent\rag_enhanced_agent.py --provider template --top-k 5
```

## DeepSeek 真实调用

PowerShell 设置环境变量：

```powershell
$env:LLM_API_KEY="你的 DeepSeek API Key"
```

调用 DeepSeek：

```powershell
.\.venv\Scripts\python.exe .\week10_rag_incident_knowledge_base\day68_rag_agent\rag_enhanced_agent.py --provider openai-compatible --base-url https://api.deepseek.com --model deepseek-chat --top-k 5
```

## 输出文件

运行后会生成：

- `day68_rag_report.json`：最终 RCA 报告。
- `day68_prompt_preview.txt`：实际发送给 LLM 的 Prompt，方便复盘。

## 验收标准

重点检查：

```json
{
  "llm_called": true,
  "provider": "openai-compatible",
  "diagnosis": {
    "summary": "...",
    "root_cause_hypothesis": "...",
    "similar_incidents": []
  }
}
```

如果使用 `template` 模式，`llm_called` 会是 `false`，这只能说明本地流程通了，不代表完成真实 LLM 接入。

## 面试复盘

RAG 在 Agent 状态机中的位置应该靠后，而不是一收到告警就检索。

原因是：只拿告警名检索，信息太薄；先调用 metrics、logs、deployments、topology 工具后，RAG query 才包含当前故障的高维特征，召回的历史案例才更准确。

最终报告中的 `similar_incidents` 字段是可解释性证据，表示 Agent 的建议不是凭空生成，而是参考了哪些历史案卷。
