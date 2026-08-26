# Day85：项目亮点提炼与证据清单

## 学习目标与前置关系

前 12 周已经积累了多个模块：Week04 的时序异常检测、Week05-07 的微服务可观测性、Week08 的 LLM 输出安全、Week09 的工具调用、Week10 的 RAG、Week11-12 的可解释 RCA。Day85 的任务是回答一个更实际的问题：简历上应该突出哪三件事，并且每一件事能否被面试官在仓库中复核。

STAR 表达中最容易失真的部分是 Result。教学项目没有真实线上流量、MTTR 或可用性数据，因此本项目不会编造“提升 30%”一类数字；使用“实现了什么能力 + 哪些文件证明它”的证据式表达。

## 代码与执行流

`generate_project_inventory.py` 调用 `packaging_tools.inventory`，扫描 `week*` 目录，并只保留确实存在的证据文件。它输出：`features`（异常检测、可观测性、RAG、RCA 各自的实现文件）、`week12_test_files`（最终工程的测试证据）和 `highlights`（两个核心项目、一个辅助项目）。

工具不是代码质量评分器。它的职责是限制包装范围：若引用的文件不存在，亮点不会被加入报告。

## 运行命令

在 **PowerShell** 中执行：

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day85_project_highlights\generate_project_inventory.py
```

预期终端打印 `Inventory: ... evidence files, 3 highlights`，并生成 [project_inventory.json](./project_inventory.json)。检查每个 `highlights[].evidence` 是否能跳转到真实源码。

## 验收与面试使用

验收：报告中有 3 条亮点；每条亮点至少有一个存在的 `evidence` 路径；主项目引用 Week12 的 CLI、RCA 服务或 API 文件。

面试时以“可解释 Agentic AIOps RCA 服务”作为主项目，因为它把告警、拓扑、指标、部署、日志与历史案例组织成完整证据链。异常检测模块是技术深度补充，微服务可观测性和 RAG 则证明你不是只调模型 API。

## 当前限制

清单使用固定的高价值文件候选表，不会自动理解所有业务语义。新增关键模块后，应在 `packaging_tools/inventory.py` 增加证据候选，而不是先写一条无法追溯的新能力。
