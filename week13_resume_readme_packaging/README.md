# Week13：简历、README 与 GitHub 包装自动化

## 本周目标

第 13 周不再增加 RCA 算法本身，而是把前 12 周已经完成的异常检测、可观测性、LLM、RAG 与 RCA 工程变成可复核的交付物。这里的关键不是“把项目写得很厉害”，而是让每一条项目亮点、每一条简历描述和每个演示结论，都能回到仓库中的真实代码、测试或 JSON 样例。

本周主项目仍是 [Week12 RCA 工程](../week12_final_project/README.md)。它使用本地 JSON 适配器模拟 Prometheus、日志平台、CMDB、发布系统与历史案例库，因此可以离线复现；它不自动重启、回滚或删除资源，所有建议都保留 Human-in-the-loop 边界。

## 工程化包装链路

```text
真实仓库文件
  -> Day85 证据清单与项目亮点
  -> Day86 README 结构/命令检查
  -> Day87 Mermaid 架构与流程图
  -> Day88 简历描述与事实一致性检查
  -> Day89 固定输入的 3 分钟 Demo
  -> Day90 GitHub 风险扫描
  -> Day91 GitHub/面试就绪汇总报告
```

包装自动化本身是可执行代码，不是人工口头确认。所有实现位于 `packaging_tools/`，只使用 Python 标准库。每个 Day 目录都有自己的 CLI 脚本和对应测试；测试统一由本目录的 `pytest.ini` 发现。

## 文件职责

| 路径 | 作用 |
| --- | --- |
| `packaging_tools/inventory.py` | 扫描真实仓库中的证据文件，生成项目清单与三条亮点。 |
| `packaging_tools/readme_quality.py` | 检查 README 的结构与本地脚本路径。 |
| `packaging_tools/diagrams.py` | 生成并校验 Mermaid 系统图、Agent 取证流程图。 |
| `packaging_tools/resume_checks.py` | 生成简洁/详细简历描述，拦截没有证据的百分比声明。 |
| `packaging_tools/demo.py` | 调用 Week12 的本地 CLI，校验最终报告字段。 |
| `packaging_tools/repository_audit.py` | 扫描密钥、缓存、禁止文件、空 README 与依赖声明。 |
| `packaging_tools/readiness.py` | 汇总检查，产出 GitHub 与面试就绪结论。 |

## 快速开始

以下命令全部在 **PowerShell 终端** 中执行：

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

预期：Day85-91 测试通过。`-B` 与 `-p no:cacheprovider` 避免本轮验证写入 Python 字节码和 pytest 缓存。

按顺序生成交付物：

```powershell
..\.venv\Scripts\python.exe -B .\day85_project_highlights\generate_project_inventory.py
..\.venv\Scripts\python.exe -B .\day86_main_readme\check_week12_readme.py
..\.venv\Scripts\python.exe -B .\day87_architecture_diagrams\generate_diagrams.py
..\.venv\Scripts\python.exe -B .\day88_resume_descriptions\generate_resume_materials.py
..\.venv\Scripts\python.exe -B .\day89_demo_materials\run_three_minute_demo.py
..\.venv\Scripts\python.exe -B .\day90_github_cleanup\audit_repository.py
..\.venv\Scripts\python.exe -B .\day91_week_review\build_portfolio_readiness.py
```

Day89 运行 `week12_final_project/run_demo.py --alert-id ALERT-071-002`。该场景中 `service_a` 的告警由下游 `service_b` 的 SQL 锁等待、错误日志与临近发布共同支撑；最终报告写入 Day89 目录，不覆盖 Week12 的已有报告。

## 验证与验收

1. Day85 清单有 3 条带真实相对路径的项目亮点。
2. Day86 不缺主项目 README 必需部分，且没有失效本地脚本路径。
3. Day87 两张 Mermaid 图均通过节点校验。
4. Day88 不包含无证据的性能百分比，关键词都有对应代码证据。
5. Day89 的剧本不超过 180 秒，报告包含根因候选、证据与建议。
6. Day90 和 Day91 没有秘密文件、空 README 或 GitHub 阻塞项。

## 面试使用

可以概括为：我没有把 README 和简历当作后期文案，而是把它们做成可审计的工程交付。项目亮点从真实代码证据生成，README 命令会被检查，演示调用可复现的本地 RCA 场景，仓库提交前会扫描密钥、缓存与空文档。这样项目在“能运行”之外，还具备可展示、可复核和可交接的边界。

## 当前限制

当前审计通过文件系统判断风险；因为练习仓库尚未初始化 Git，它不能判断某风险文件是否已经被提交。提交到 GitHub 前，应先执行 Day90，再在 Git 环境中检查 `git status --ignored` 和 `git ls-files`。README 命令检查只验证仓库内脚本目标，不会替代 Docker、Prometheus、Grafana 或云环境的运行验证。
