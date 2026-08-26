# Day86：主项目 README 质量检查

## 学习目标与前置关系

README 是陌生人判断项目是否可运行的第一层接口。它必须回答：项目是什么、数据如何流动、在 Windows 上怎样运行、返回什么、如何验证、目前不能做什么。第 12 周的 [主 README](../../week12_final_project/README.md) 已经说明了 FastAPI、CLI、测试与 Docker；Day86 为这些陈述增加机械检查。

## 检查规则与代码

`check_week12_readme.py` 调用 `packaging_tools.readme_quality`，检查六类信息：`项目定位`、`快速开始`、`架构与数据流`、`接口与样例`、`验证与验收`、`当前限制`。检查器允许合理别名，例如“目录与职责”可作为架构说明，“一键验证”可作为验收说明。

它还会从 PowerShell 代码块抽取本地 `.py` 与 `.ps1` 目标并确认文件存在。它不会把 `docker compose`、浏览器 URL 或 `uvicorn -m` 当作能被静态文件检查完全证明的命令；这些仍需通过 Week12/Day89 的真实运行验证。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day86_main_readme\check_week12_readme.py
```

预期生成 [readme_quality_report.json](./readme_quality_report.json)。`passed: true` 表示主项目 README 的结构完整，且静态可识别的脚本路径没有失效；`missing_sections` 或 `invalid_commands` 非空时，应先修 README。

## 验收与面试使用

验收：报告覆盖所有必需部分，`invalid_commands` 为空。随后可让同学仅参考 Week12 README 从虚拟环境安装、运行 CLI 或访问 `/docs`，这是“陌生人能跑起来”的人工验收。

面试时可以说明：我把 README 视为工程契约，运行命令和 API 示例不是写完就算，而是有独立检查器避免路径漂移；同时明确本地 JSON 数据源与人工审批边界，避免把教学 Demo 说成生产平台。

## 当前限制

标题/关键字审计不能证明架构正确，也不能启动 Docker。它适合发现文档缺段、路径写错这类低成本但常见的 GitHub 交付问题。
