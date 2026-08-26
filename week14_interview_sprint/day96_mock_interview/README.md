# Day 96：项目模拟面试与评分卡

## 10 分钟讲述模板

1. 背景：微服务告警噪声大，静态阈值难以定位根因。
2. 数据：我先构造 Metrics，再加入 Logs、Traces、Deployments、Topology 和 RAG 案例库。
3. 算法：异常检测覆盖 Z-score、Rolling Z-score、Isolation Forest。
4. 工程：FastAPI 服务、Prometheus 指标、Grafana 大盘、结构化日志、API 封装。
5. Agent：固定流程收集证据，RAG 召回历史案例，输出 RCA 报告。
6. 边界：本项目保留人工确认，不让 LLM 直接执行高危修复。

## 被追问时的抓手

所有回答尽量回到一句话：我不是让模型猜，而是让模型基于工具拿到的证据做总结。

## 五个核心问题

| ID | 追问方向 | 回答必须出现 |
|---|---|---|
| Q01 | 延迟升高如何排查 | Metrics、Trace 关键路径、Logs、发布 |
| Q02 | LLM 如何安全落地 | 结构化输出、证据引用、Human-in-the-loop |
| Q03 | 异常检测怎么选型 | 分布、窗口、类不平衡、Precision/Recall/F1 |
| Q04 | Agent 如何调用工具 | 固定流程、参数契约、执行轨迹、失败降级 |
| Q05 | RAG 有什么价值 | 标签过滤、历史案例引用、幻觉与知识更新 |

`sample_answers.json` 使用 0–5 分记录每题自评和备注，同时按技术准确性、证据锚定、表达清晰度、安全边界四个维度评分；`score_interview.py` 既计算兼容旧格式的总分，也按带权 rubric 找出被总分掩盖的薄弱维度。

## 运行方式

先录音或口述 10 分钟，再编辑 `sample_answers.json`，最后运行：

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day96_mock_interview\score_interview.py
```

结果写入 `mock_interview_feedback.json`。顶层 `decision=ready` 只表示当前自评分达到 80%，`rubric_evaluation` 则展示维度均分和薄弱项；两者都不是客观录用概率。最好让同学或导师按同一 rubric 独立评分，降低自我评价偏差。

## 回答结构

每个项目追问尽量按四步回答：先给一句结论；再解释架构或原理；随后引用仓库中的代码/测试/输出；最后主动说明局限和生产升级。不要堆技术名词，也不要声称做过没有真实证据的线上规模。

## 验收

- [ ] 10 分钟讲述没有跳过数据流和验证结果。
- [ ] 每个关键技术词都能指向仓库文件。
- [ ] 被追问失败时先说明证据不足，而不是编造。
- [ ] Q02 明确高风险处置需要 Human-in-the-loop。
- [ ] 根据评分卡完成至少一轮针对性复述。
