# Day88：简历项目描述与事实一致性

## 学习目标与前置关系

Day85 已经为项目能力建立证据路径，Day88 将这些事实压缩成一段简洁版和一段详细版简历描述。目标岗位关键词来自 Agentic AIOps 的真实工作面：AIOps、LLM Agent、Tool Calling、RAG、RCA、Prometheus。关键词不是堆砌，每个词都需要对应文件证明。

## 代码与规则

`generate_resume_materials.py` 先调用 Day85 同一套 inventory，再生成：

- `resume_descriptions.md`：一段适合一页简历的简洁描述，以及三条可展开的详细描述；
- `resume_consistency_report.json`：关键词匹配、对应源文件和无证据数字声明检查结果。

检查器专门拦截 `99.99%`、`30%` 之类性能百分比。因为这个仓库没有线上 SLO 或基准实验数据，写出这类数字会使简历从“可验证项目”变成无法审计的承诺。可以写“构建”“封装”“输出”“保留人工审批”，但不要写“生产级”“零误报”或虚构效率提升。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day88_resume_descriptions\generate_resume_materials.py
```

预期终端显示 `Resume audit passed: True`，并更新 [resume_descriptions.md](./resume_descriptions.md) 与 [resume_consistency_report.json](./resume_consistency_report.json)。如果显示 `missing_evidence_paths`，说明某个关键词的引用文件名称发生了变化，应修复映射或删去该表述。

## 简历使用建议

简洁版适合简历项目条目；详细版适合面试时展开：先讲 FastAPI 和 RCA API 的工程边界，再讲多源 Tool Calling 的固定取证流程，最后讲 RAG 和结构化输出如何降低幻觉。不要把 LLM 描述成根因事实的来源，它只是证据约束下的摘要或规划组件。

## 验收与局限

验收：六个关键词都出现、所有证据路径存在、`unsupported_claims` 为空。检查器只能识别明显的百分比表现声明，不能自动判断中文叙述是否夸大；提交前仍应人工逐句对照 Day85 的证据清单。
