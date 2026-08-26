# Day 54 - 告警总结 CLI（真实 LLM 版本）

## 1. 今日目标

第 54 天把前几天的能力串成一个命令行工具：

```powershell
python summarize_alert.py --alert alert.json --output report.json
```

这个 CLI 的职责：

- 读取 Day51 的 `alert.json`。
- 读取 Day52 的指标摘要和日志片段。
- 构造 AIOps 诊断 Prompt。
- 调用模拟 LLM 或真实 OpenAI-compatible LLM。
- 使用 Day53 的 `parse_llm_json()` 进行防御性解析。
- 输出结构化 `report.json`。

## 2. 输入和输出

输入是机器产生的原始证据：

- `alert.json`
- `metrics_summary.json`
- `log_snippets.json`

输出是面向人类和 Agent 的诊断报告：

- `summary`
- `potential_impact`
- `suspected_service`
- `root_cause_hypothesis`
- `suggested_next_steps`
- `confidence`
- `safe_to_auto_recover`

核心区别：

> 输入是 Raw Evidence，输出是 Actionable Operational Intelligence。

## 3. 先跑 Mock 模式

Mock 模式不需要 API Key，先用它验证本地流水线。

```powershell
cd C:\path\to\aiops-practice\week08_llm_alert_summarizer\day54_alert_summary_cli
..\..\.venv\Scripts\python.exe .\summarize_alert.py --provider mock --output .\report_mock.json
```

测试 Markdown 污染：

```powershell
..\..\.venv\Scripts\python.exe .\summarize_alert.py --provider mock --mock-mode markdown --output .\report_markdown.json
```

测试坏 JSON 兜底：

```powershell
..\..\.venv\Scripts\python.exe .\summarize_alert.py --provider mock --mock-mode broken --output .\report_broken.json
```

## 4. 真实 LLM 调用

本脚本使用 OpenAI-compatible Chat Completions HTTP 接口，不依赖 `openai` Python 包。

PowerShell 设置环境变量：

```powershell
$env:LLM_API_KEY="你的 API Key"
$env:LLM_BASE_URL="https://api.openai.com/v1"
$env:LLM_MODEL="你的模型名"
```

然后运行：

```powershell
..\..\.venv\Scripts\python.exe .\summarize_alert.py --provider openai-compatible --output .\report_real.json
```

如果你的服务商不支持 JSON mode，可以加：

```powershell
..\..\.venv\Scripts\python.exe .\summarize_alert.py --provider openai-compatible --disable-json-mode --output .\report_real.json
```

## 5. 参数说明

| 参数 | 作用 |
| --- | --- |
| `--provider mock` | 使用本地模拟 LLM 输出 |
| `--provider openai-compatible` | 调用真实 OpenAI-compatible 接口 |
| `--api-key-env` | API Key 所在环境变量，默认 `LLM_API_KEY` |
| `--base-url` | API Base URL，默认读取 `LLM_BASE_URL` |
| `--model` | 模型名，默认读取 `LLM_MODEL` |
| `--temperature` | 采样温度，建议低一些 |
| `--max-tokens` | 最大输出 token 数 |
| `--disable-json-mode` | 关闭 `response_format={"type":"json_object"}` |

## 6. 为什么保留 Mock 模式

真实 LLM 会受到网络、Key、余额、模型名、服务商兼容性影响。

Mock 模式用于验证本地工程链路：

```text
alert.json -> prompt -> mock LLM output -> Day53 parser -> report.json
```

真实模式用于验证集成链路：

```text
alert.json -> prompt -> remote LLM API -> Day53 parser -> report.json
```

两者共存，才能既方便学习，又贴近线上工程。

## 7. 失败时怎么看

如果 API Key 缺失，报告会是：

```json
{
  "report_status": "error",
  "diagnosis": {
    "summary": "LLM call failed before a diagnosis could be generated.",
    "root_cause_hypothesis": "llm_call_failed"
  }
}
```

这不是脚本崩溃，而是优雅降级。

你应该检查：

- `LLM_API_KEY` 或 `OPENAI_API_KEY` 是否设置。
- `LLM_BASE_URL` 是否正确。
- `LLM_MODEL` 是否正确。
- 服务商是否支持 JSON mode。

## 8. 面试表达

这个 CLI 已经具备 Agent Tool 的雏形。

它不是聊天脚本，而是一个稳定的流水线节点：

1. 上游输入告警 JSON。
2. 中间调用 LLM 进行信息蒸馏。
3. 下游得到结构化报告 JSON。
4. 如果 LLM 输出漂移，由 Day53 Parser 兜底。

在真实 Agentic AIOps 中，后续可以把这个 CLI 包装成 Webhook、K8s Job 或 Function Calling Tool。
