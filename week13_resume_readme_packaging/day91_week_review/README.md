# Day91：包装周复盘与就绪报告

## 学习目标与前置关系

Day91 把 Day85-90 的独立结果汇总为一次 GitHub 与面试就绪判断。它体现的是 Agentic AIOps 中同样重要的“元可观测性”：不仅要观测业务系统，也要保留诊断和交付流程本身的执行痕迹。

## 聚合逻辑

`build_portfolio_readiness.py` 收集五类检查：项目清单是否得到 3 条可追溯亮点、Week12 README 是否完整、简历是否有无证据声明、Day89 Demo 是否产出合格报告、仓库是否存在提交阻塞项。它将每项归一化为 `pass` 或 `fail`，然后由 `packaging_tools.readiness` 计算 `ready_for_github` 与 `blockers`。

运行 Day91 前先执行 Day85-90，尤其是 Day88 和 Day89；Day91 不会悄悄伪造缺失的简历或 Demo 产物。这样当报告失败时，失败原因可追溯到具体 Day，而不是给出含糊的“项目不完整”。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day91_week_review\build_portfolio_readiness.py
```

预期生成 [portfolio_readiness_report.json](./portfolio_readiness_report.json)。若 `ready_for_github` 为 `false`，优先处理 `blockers`：密钥/禁止文件/空 README 是提交阻塞项；缺少 Demo 通常表示需要先运行 Day89。

## 五分钟面试复盘

按以下顺序讲述：

1. 背景：静态阈值和单点脚本无法处理微服务级联故障与告警噪声。
2. 架构：Metrics、Logs、Traces、Deployments、Topology、RAG 为 RCA 提供正交证据。
3. 实现：FastAPI API 接收告警，固定 SOP 查询工具，规则引擎生成带证据与限制的 RCA 报告。
4. 难点：区分报警服务与根因服务、压缩日志上下文、约束 LLM 输出并保持人工审批。
5. 不足：本地 JSON 是可复现教学适配器，生产要接入 Prometheus、Loki/ELK、OTel、CMDB、CI/CD 并增加权限和审计。

## 当前限制

就绪报告是提交前质量门，不是简历投递成功率预测器；它也无法替代面试中的现场解释。它的价值在于把可验证事实、Demo 产物和明确限制放到同一份 JSON 中，便于自己复习和向他人交接。
