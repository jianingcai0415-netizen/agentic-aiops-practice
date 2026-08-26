# Week 08: LLM 告警摘要

## 本周目标

将告警、指标摘要和压缩后的日志证据组装成受约束 Prompt，调用 OpenAI-compatible LLM，并用防御性 JSON 解析、Schema 校验、重试和降级生成可审计报告。

## 处理流程

```text
alert.json
-> 时间/服务对齐
-> 日志过滤与 Top N 压缩
-> Prompt 模板
-> OpenAI-compatible API
-> JSON 清洗与 Schema 校验
-> report.json / fallback
```

## 每日入口

| 天数 | 目录 | 重点 |
| --- | --- | --- |
| Day50 | `day50_llm_basics/` | Prompt、Context、幻觉与结构化输出 |
| Day51 | `day51_alert_schema/` | 告警 JSON 数据契约 |
| Day52 | `day52_prompt_template/` | Role/Task/Context/Format |
| Day53 | `day53_structured_output_parser/` | Markdown 清洗、解析、Schema 校验 |
| Day54 | `day54_alert_summary_cli/` | 真实 API CLI 与 Provider 配置 |
| Day55 | `day55_context_compression/` | 日志压缩、证据引用、时间对齐 |
| Day56 | `day56_week_review/` | 多场景回归与周总结 |

## 模型切换

代码通过 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL` 接入 OpenAI-compatible Provider。切换 DeepSeek 等兼容服务时只调整配置，不改变输入输出契约。密钥只能通过环境变量注入，不能提交到仓库。

LLM 只负责信息蒸馏和基于证据的解释，不拥有数据采集权或高危执行权。
