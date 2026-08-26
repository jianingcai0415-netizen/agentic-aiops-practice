# Day 98：总复盘与最终就绪审计

## 已掌握

- Python 日志分析、CSV 清洗、Pandas 特征工程。
- Z-score、Rolling Z-score、Isolation Forest 异常检测。
- FastAPI 微服务、Service A -> Service B 调用链、故障注入。
- Prometheus 指标、PromQL、Grafana Dashboard、告警规则。
- 结构化日志、trace_id、OpenTelemetry 概念。
- LLM Prompt、结构化输出解析、上下文压缩。
- Agent 工具调用、固定流程 RCA、RAG 历史案例检索。

## 待加强

- 真实 Prometheus/Jaeger/ELK 接入。
- 更完整的 OpenTelemetry 自动埋点与 Trace 后端。
- LLM 真实 API 的稳定重试、限流和安全审计。
- RAG 的向量数据库持久化与 rerank。

## 下一阶段

1. 把 `week12_final_project` 作为主项目继续打磨。
2. 录制 3 分钟演示或准备截图。
3. 把 README、简历描述和面试问答统一成同一套叙事。
4. 开始投递，同时根据面试反馈补短板。

## 自动审计做什么

`readiness_audit.py` 检查第 14 周七个目录、每日必需源文件和 README，并验证跨周主证据仍然存在：Week 11 RCA Pipeline、Week 12 FastAPI App、Week 13 Readiness Aggregator。这样工程重构造成路径变化时，最终检查会明确报出缺口。

此外，脚本会扫描整个仓库的 `week01` 到 `week14`，并把异常检测、可观测性、LLM Agent、RAG 和 RCA 工程五类能力映射到真实证据路径。这里检查的是“课程产物覆盖”，不是把目录存在误写成能力熟练度。

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day98_final_review\readiness_audit.py
```

结果保存为 `final_readiness_report.json`：

- `ready`：文件和跨周证据是否齐全。
- `mastered`：当前项目已经有代码支撑的能力。
- `gaps`：缺失目录、文件、空 README 和跨周证据。
- `course_readiness`：14 周覆盖数、缺失周和五类核心能力的证据路径。
- `next_plan`：下一阶段的生产接入与投递动作。

`ready=true` 只代表仓库结构通过检查，不代表已经具备生产 SRE 水平。真正的就绪还要包含你能独立写代码、解释输出、处理追问和诚实说明边界。

## 最终运行顺序

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider

cd ..\week12_final_project
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider
..\.venv\Scripts\python.exe -B .\scripts\run_e2e.py

cd ..\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
..\.venv\Scripts\python.exe -B .\day91_week_review\build_portfolio_readiness.py

cd ..\week14_interview_sprint
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider
..\.venv\Scripts\python.exe -B .\day98_final_review\readiness_audit.py
```

## GitHub 提交前清单

- [ ] 不提交 `.venv`、`__pycache__`、`.pytest_cache`、API Key 和临时日志。
- [ ] 根 README 的启动命令与当前目录结构一致。
- [ ] Week 11–14 的测试全部重新运行。
- [ ] Docker 未实跑时明确写“配置验证”，不声称容器部署成功。
- [ ] 简历声明通过 Day 97 审计。
- [ ] 录制一次三分钟 Demo 和一次十分钟项目讲述。
