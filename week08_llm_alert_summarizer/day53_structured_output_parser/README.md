# Day 53 - LLM 结构化输出解析

## 1. 今日目标

第 53 天的目标是实现 `parse_llm_json()`，让程序能稳健处理 LLM 返回的 JSON。

LLM 输出不能直接相信，必须经过：

1. 文本清洗
2. JSON 解析
3. Schema 校验
4. 错误降级或重试提示

## 2. 为什么不能直接 json.loads()

LLM 可能返回：

- Markdown 代码块：```json ... ```
- 前后废话：好的，我的分析如下...
- 半截 JSON：少了右花括号
- 字段缺失：没有 `confidence` 或 `next_steps`
- 类型错误：`need_more_info` 返回字符串而不是布尔值

所以线上系统必须防御性解析。

## 3. parse_llm_json 的三层防线

| 层级 | 作用 |
| --- | --- |
| Sanitization | 从 LLM 文本中提取 JSON 对象 |
| Parsing | 使用 `json.loads()` 转成 Python 字典 |
| Validation | 检查必须字段和字段类型 |

## 4. 为什么要返回 error 结构而不是直接崩溃

在 Agentic AIOps 流水线里，LLM 只是一个节点。

如果解析失败，程序不能直接崩溃，而应该返回：

```json
{
  "status": "error",
  "stage": "parse",
  "message": "错误原因",
  "retry_instruction": "让 LLM 重新输出 JSON 的纠错提示"
}
```

这样上游调度器可以决定：

- 重新调用 LLM
- 降级到人工工单
- 终止自动恢复流程

## 5. 线上系统为什么不能完全相信模型输出

大模型是概率系统，不是传统确定性函数。

即使测试 1000 次都返回正确 JSON，线上仍可能发生：

- 输出漂移
- 幻觉
- 字段缺失
- 危险建议
- 格式污染

所以 AIOps 系统必须采用 Zero Trust for AI：

> LLM 输出必须经过解析、校验、安全过滤后，才能进入后续自动化流程。

## 6. 和第 52 天的关系

第 52 天用 Prompt 要求模型输出 JSON。

第 53 天假设模型仍然可能不听话，于是用代码兜底。

Prompt 是第一道约束，Parser 是第二道防线。

## 7. 运行方式

PowerShell：

```powershell
cd C:\path\to\aiops-practice\week08_llm_alert_summarizer\day53_structured_output_parser
..\..\.venv\Scripts\python.exe .\parse_llm_output.py
```

你应该观察 5 种结果：

```text
good_output                 -> status: ok
markdown_polluted_output    -> status: ok
chatter_output              -> status: ok
broken_output               -> status: error, stage: parse
missing_field_output        -> status: error, stage: schema
```

## 8. 面试表达

在 AIOps 场景中，LLM 的输出不能被直接当作事实或指令。

我们必须把它当成不可信外部输入，用解析、Schema 校验、重试和降级机制包起来，才能接入线上自动化排障链路。
