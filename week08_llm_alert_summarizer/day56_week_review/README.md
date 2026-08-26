# Day56 Week Review - LLM Alert Summarizer

第 56 天是 Week08 的收口复盘：把前面几天拆开的能力串成一条可运行的 Agentic AIOps 告警总结流水线。

本目录不再保留临时测试文件，重点保留可复习、可运行、可面试讲解的内容：样例输入、批量运行脚本、输出报告和这份 README。

## 1. 项目定位

本模块模拟 Prometheus / Alertmanager 触发告警后，AIOps 系统如何把告警、指标快照、压缩后的日志证据交给 LLM，生成结构化诊断报告。

它不是一个“让大模型凭空猜故障”的脚本，而是一条证据驱动的诊断流水线：

```text
alert.json
+ metrics_summary.json
+ compressed_log_evidence.json
-> run_week08_demo.py
-> day55_context_compression/summarize_with_evidence.py
-> LLM / mock provider
-> safe JSON parser
-> reports/*_report.json
```

面试表达时，可以这样概括：

> 我把大模型定位为“有证据约束的信息蒸馏引擎”。它负责把机器侧的告警、指标和 Top-N 日志证据压缩成可读、可审计、可继续被 Agent 使用的结构化报告，但不负责采集事实，也不直接执行高危恢复动作。

## 2. 目录说明

```text
day56_week_review/
  prepare_examples.py       # 生成 3 组典型 AIOps 告警样例
  run_week08_demo.py        # 批量调用 Day55 诊断脚本
  examples/                 # 输入样例，每个子目录是一种故障场景
  reports/                  # 输出报告
  README.md                 # 本复盘文档
```

Day55 和 Day56 的边界：

| 天数 | 作用 | 输入规模 | 核心价值 |
|---|---|---:|---|
| Day55 | 单条告警 + 日志证据压缩后总结 | 1 个 case | 验证 RAG、证据引用、抗幻觉 Prompt |
| Day56 | 批量运行多个告警场景 | 多个 case | 验证系统泛化能力与 README 交付质量 |

## 3. 三个验收样例

### 01_true_positive_db_timeout

高延迟告警 + 明确的 `service_b` 库存数据库超时日志。

预期结论：模型应将根因倾向定位到 `service_b` 的库存数据库查询超时，而不是只说 `service_a` 慢。

### 02_evidence_missing_cpu_spike

CPU 升高，但没有错误日志证据。

预期结论：模型应输出“证据不足 / 需要更多信息”，不能捏造数据库、Redis 或网络故障。这是检验抗幻觉能力的关键样例。

### 03_cascading_failure

多个上游接口出现 5xx，但 Top-N 日志显示 `service_b` 更高频、更底层。

预期结论：模型应识别级联故障，把 `service_a` 视为受害者，把下游 `service_b` 作为优先排查对象。

## 4. 运行命令

进入目录：

```powershell
cd C:\path\to\aiops-practice\week08_llm_alert_summarizer\day56_week_review
```

重新生成样例：

```powershell
..\..\.venv\Scripts\python.exe .\prepare_examples.py
```

使用 mock provider 跑完整周复盘，不消耗 API：

```powershell
..\..\.venv\Scripts\python.exe .\run_week08_demo.py --provider mock
```

使用 DeepSeek 这类 OpenAI-Compatible 接口：

```powershell
..\..\.venv\Scripts\python.exe .\run_week08_demo.py --provider openai-compatible --api-key-env DEEPSEEK_API_KEY --base-url "https://api.deepseek.com" --model "deepseek-v4-flash" --max-tokens 2500
```

如果模型返回 JSON 被截断，优先增大 `--max-tokens`；如果服务商不兼容 JSON mode，再加：

```powershell
..\..\.venv\Scripts\python.exe .\run_week08_demo.py --provider openai-compatible --api-key-env DEEPSEEK_API_KEY --base-url "https://api.deepseek.com" --model "deepseek-v4-flash" --max-tokens 3500 --disable-json-mode
```

设置 DeepSeek API Key 的 PowerShell 示例：

```powershell
$env:DEEPSEEK_API_KEY="你的key"
```

## 5. 输入输出契约

### 输入 1: alert.json

最小必需字段：

| 字段 | 作用 |
|---|---|
| `alert_name` | 告警语义，如 `HighLatency`、`HighCPU` |
| `service` | 空间锚点，限定排查服务 |
| `severity` | 告警级别，影响排查优先级 |
| `starts_at` | 时间锚点，用于截取日志窗口 |
| `metric` | 触发告警的指标 |
| `value` | 当前指标值 |
| `threshold` | 告警阈值 |

### 输入 2: metrics_summary.json

用于补充定量证据，例如 QPS、错误率、P95 延迟、受影响接口。

### 输入 3: compressed_log_evidence.json

来自 Day55 的上下文压缩思想，只保留高价值证据：

```json
{
  "compression_strategy": "time_window + error_filter + top_n",
  "top_errors": [
    {
      "evidence_id": "log_top_1",
      "error_signature": "service_b:inventory_db_lookup_failed:Inventory database timeout.",
      "count": 23,
      "last_seen": "2026-08-22T10:05:12+08:00",
      "services": ["service_b"],
      "example_trace_id": "trace-db-timeout-001",
      "example_message": "Inventory database timeout."
    }
  ]
}
```

### 输出: reports/*_report.json

重点看这些字段：

| 字段 | 含义 |
|---|---|
| `report_status` | `ok` 表示成功拿到并解析诊断 JSON，`error` 表示模型输出未通过解析 |
| `diagnosis.summary` | 告警摘要 |
| `diagnosis.suspected_service` | 最可能故障服务 |
| `diagnosis.root_cause_hypothesis` | 根因假设 |
| `diagnosis.evidence` | 支撑判断的日志或指标证据 |
| `diagnosis.next_steps` | 建议检查项 |
| `diagnosis.need_more_info` | 是否需要继续查更多证据 |
| `diagnosis.safe_to_auto_recover` | 是否建议自动恢复，当前阶段通常应保持谨慎 |

如果看到 `diagnosis: null`，通常不是业务结论为空，而是模型原始输出没有被安全解析器成功转成合法 JSON。此时检查 `raw_llm_output` 和 `parse_error`，常见原因是模型输出被截断、混入 Markdown、少了右花括号，或 JSON mode 与当前服务商兼容性不好。

## 6. DeepSeek / 其他模型切换逻辑

`run_week08_demo.py` 本身不直接调用模型，它只是把参数转发给 Day55 的 `summarize_with_evidence.py`。

需要替换的通常是四个参数：

| 参数 | DeepSeek 示例 | 含义 |
|---|---|---|
| `--provider` | `openai-compatible` | 使用兼容 OpenAI Chat Completions 的调用方式 |
| `--api-key-env` | `DEEPSEEK_API_KEY` | 从哪个环境变量读取 key |
| `--base-url` | `https://api.deepseek.com` | 服务商 API 地址 |
| `--model` | `deepseek-v4-flash` | 模型名 |

这体现了工程上的解耦：上层 Demo 不绑定具体模型厂商，只依赖统一的输入输出契约。

## 7. 复盘重点

### LLM 在 AIOps 中做什么

- 将告警、指标和日志证据进行语义对齐。
- 把机器侧碎片信息总结成 SRE 能快速理解的报告。
- 输出结构化 JSON，供后续 Agent 状态机继续判断。
- 在证据不足时诚实返回“不足以判断”，而不是编造根因。

### LLM 不应该做什么

- 不负责采集实时事实，事实必须来自 Metrics / Logs / Traces。
- 不应该凭空生成不存在的服务名、IP、日志或命令。
- 不应该直接执行重启、删除、扩容等高危动作。
- 不应该绕过 JSON 解析器和安全校验层。

### 为什么要准备多个样例

单个样例只能证明“跑通了”。多个样例才能证明 Prompt 和流水线具有基本泛化能力：

- 标准命中场景验证诊断能力。
- 证据缺失场景验证抗幻觉能力。
- 级联故障场景验证多源证据归因能力。

## 8. 面试 3 分钟表达

这周我完成了一个面向 Agentic AIOps 的 LLM 告警总结原型。它的输入不是原始海量日志，而是经过本地规则过滤和 Top-N 聚合后的告警证据包，包括告警 JSON、指标快照和压缩日志证据。

系统先通过 Day55 的证据约束 Prompt 将这些信息交给大模型，再通过安全 JSON 解析器拦截模型输出，最后生成结构化诊断报告。Day56 的重点是把单条告警扩展成多场景批量验证：标准数据库超时、证据缺失 CPU 飙高、以及下游服务引发的级联故障。

我的设计原则是：LLM 负责语义总结、信息蒸馏和基于证据的根因假设；Metrics、Logs、Traces 负责提供事实；Python 代码负责压缩上下文、校验结构和控制执行边界。这样可以最大限度降低幻觉风险，也为后续接入 Function Calling 和自动化 Runbook 打下基础。
