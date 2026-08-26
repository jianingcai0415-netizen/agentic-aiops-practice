# Day87：架构图与 Agent 流程图

## 学习目标与前置关系

Week05-07 已经建立 Metrics、Logs、Traces 三大可观测性支柱；Week09 建立指标、日志、发布与拓扑工具；Week10 使用 RAG 提供历史案例；Week12 把它们收敛为 RCA API。Day87 的工作是把这些分散模块表达为两张能用于 README、面试和代码评审的图。

图不是装饰。系统图回答“事实从哪来、报告给谁看”；Agent 流程图回答“诊断为什么会收敛、为什么 LLM 不能凭空做决定”。

## 图的语义

`system_architecture.mmd` 表达：FastAPI 服务产生指标、日志与 Trace Context；Prometheus 拉取指标并支持 Grafana；Alert JSON 与其他证据进入 RCA Agent；RAG 只提供历史参考；最终报告必须经过人工复核。

`agent_diagnostic_flow.mmd` 表达固定 SOP：先查拓扑，再查指标、发布、日志和历史案例，之后进行透明规则评分并生成报告。这个顺序避免一收到“service_a 慢”就直接把锅判给 service_a；Agent 先沿调用关系检查下游服务。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day87_architecture_diagrams\generate_diagrams.py
```

预期在 `artifacts/` 下得到 `system_architecture.mmd`、`agent_diagnostic_flow.mmd` 与 `diagram_validation.json`。校验器会确认系统图至少出现 Prometheus、Logs、Traces、RAG、RCA Report，流程图至少出现拓扑、指标、发布、日志、RAG、RCA Report。

将 `.mmd` 内容粘贴到支持 Mermaid 的 GitHub README、Markdown Preview 或 Mermaid Live Editor 即可渲染；它不依赖在线服务才能生成源文件。

## 验收与面试使用

验收：`diagram_validation.json` 中两项 `valid` 都为 `true`。讲图时按“告警触发 -> 工具取证 -> 规则/LLM 总结 -> 人工确认”叙述，不要将 RAG 画成事实数据源，也不要暗示 Agent 会自动执行回滚。

面试中的高分表达是：Metrics 回答何时、什么异常；Traces/Topology 回答异常在何处传播；Logs 回答为什么发生；RAG 提供历史排障经验。它们是正交证据，LLM 只能在证据链收集完后做结构化总结。

## 当前限制

该校验器验证 Mermaid 起始语法和必须节点，不执行真实图形渲染，也不会验证图中的每条边是否与线上服务图一致。生产环境应从 OpenTelemetry/CMDB 自动导出服务图，并做版本化管理。
