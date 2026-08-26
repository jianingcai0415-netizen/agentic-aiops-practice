# Day 97：简历与 GitHub 事实一致性

## 最终检查清单

- 简历中的技术词必须能在仓库里找到对应代码或文档。
- 不写“精通”，优先写“实现、构建、封装、对比、验证”。
- 项目描述要包含 AIOps、LLM Agent、Tool Calling、RAG、RCA、Prometheus。
- GitHub README 和简历中的项目名称保持一致。
- 不放 API Key、真实生产域名、个人隐私日志。

## 推荐项目名

Agentic AIOps RCA Demo: Evidence-driven Root Cause Analysis for Microservices

## 自动检查

`resume_claims.json` 把每条简历描述和对应仓库证据绑定。例如 FastAPI RCA API 必须能指向 `week12_final_project/aiops_rca/api/app.py` 和 API 测试；RAG 描述必须能指向 Day 68/69 的真实代码。

`check_resume_claims.py` 会检查：

- 证据路径是否真实存在。
- 是否出现 `100%`、`99.9%`、`零误报`、`生产级` 等无法证明的夸大词。
- 每条声明是否有至少一个代码、测试或文档证据。
- 证据文件是否真的包含声明要求的关键实现 token，而不是只凭“路径存在”通过。
- 每份证据的 SHA-256，便于识别后续修改造成的证据漂移。

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day97_resume_final\check_resume_claims.py
```

输出写入 `resume_consistency_result.json`。只有 `consistent=true` 才代表路径、关键实现 token 和夸大词检查通过；它不能替代人工检查语法、篇幅和岗位匹配度。

## 推荐简历描述

简洁版：构建面向微服务告警的 Agentic AIOps RCA Demo，融合拓扑、Metrics、Logs、Deployments 与 RAG 历史案例，通过可解释规则生成带证据引用和置信度的结构化报告，并使用 FastAPI、pytest、Docker 完成 API 化与可复现验证。

详细版可拆为三条：

- 封装 Global/Rolling Z-score 与 Isolation Forest，使用 Precision、Recall、F1 对比单指标动态基线和多维组合异常。
- 实现 Prometheus 指标、结构化日志、Trace ID、发布记录和服务拓扑的证据化 RCA 工具链，区分上游受害者与下游根因。
- 将 RCA 能力拆分为 Tool/Agent/API 模块，提供 FastAPI 接口、14 个 Week 12 测试、Docker Compose 和端到端 Demo，并保留人工审批边界。

所有数字在投递前都要重新运行测试确认，不要把本地 Demo 结果包装成生产 SLA。

## 验收

- [ ] `resume_claims.json` 所有路径存在。
- [ ] 简历和 GitHub 使用同一项目名称与技术边界。
- [ ] 能解释每个关键词在代码中的位置。
- [ ] 删除无法回答追问的术语和虚构性能数据。
