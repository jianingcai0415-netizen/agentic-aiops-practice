# Day90：GitHub 提交前仓库审计

## 学习目标与前置关系

工程项目提交到 GitHub 前的最大风险通常不是算法错误，而是秘密泄露、环境目录、调试日志、缓存或空文档。Day90 把这些检查做成本地工具，避免依靠“我应该已经清理了”的记忆。它与 Day85 的证据清单互补：Day85 证明该展示什么，Day90 检查不该展示什么。

## 扫描内容与安全边界

`audit_repository.py` 使用 `packaging_tools.repository_audit` 扫描：

- 本地 `.env`、私钥命名文件和常见 token 形态；报告只记录文件路径，不输出密钥内容；
- `__pycache__`、`.pytest_cache` 等缓存目录；它们会作为清理提示而非秘密；
- `.log`、`.pyc`、`Thumbs.db` 等禁止提交文件；
- 内容为空的 `README.md`；
- 根目录 `requirements.txt`、`pyproject.toml`、`package.json` 与 `.gitignore` 是否存在。

扫描有意跳过 `.venv`、`.git`、`node_modules`，避免读取依赖包或 Git 内部对象。根目录 `.gitignore` 已声明常见缓存、虚拟环境和 `.env` 规则，但在 Git 尚未初始化时，工具只能发现风险，不能确认文件是否已被跟踪。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day90_github_cleanup\audit_repository.py
```

预期生成 [repository_audit_report.json](./repository_audit_report.json)。`status: pass` 要求没有密钥、空 README 与禁止文件；`cache_directories` 即使非空也表示“需要保持忽略/清理”的提示，不代表缓存已经进入 Git。

## GitHub 前的人工验收

初始化 Git 后，在项目根目录执行：

```powershell
git status --ignored
git ls-files
```

确认 `.venv/`、`__pycache__/`、`.pytest_cache/`、`.env`、临时 `.log` 不在待提交列表。保留小型 `data/*.json`、示例报告、测试和 README，因为它们使项目无需外部基础设施即可复现。

## 面试与当前限制

仓库整洁体现交付意识：别人能复现代码，但不会得到你的本地环境、token 或调试噪声。当前扫描使用常见模式，不等同于企业 DLP/密钥扫描平台；生产提交仍应由 pre-commit、GitHub Secret Scanning 和 CI 共同兜底。
