# 第 2 周：接口健康检查工具与 FastAPI 入门

## 本周目标

掌握 `requests`、异常处理、JSON 报告、命令行参数和 FastAPI 基础。完成一个能检测 URL 状态码和响应时间的小工具，并封装成 API。

## 第 8 天：requests 基础

- 知识：HTTP 请求、状态码、响应时间、超时。
- 任务：请求一个 URL 并打印状态码和耗时。
- 编码：使用 `requests.get(url, timeout=3)`。
- 验收：能输出 `status_code` 和 `elapsed.total_seconds()`。
- 复盘：解释 `timeout` 为什么对监控工具重要。

## 第 9 天：批量读取 URL

- 知识：配置文件读取、循环、空行过滤。
- 任务：创建 `urls.txt`，逐行读取 URL 并检测。
- 编码：实现 `load_urls(file_path: str) -> list[str]`。
- 验收：终端输出每个 URL 的检测结果。
- 复盘：说明为什么 URL 不应该写死在代码里。

## 第 10 天：异常处理和失败记录

- 知识：`try/except`、网络异常、失败兜底。
- 任务：处理超时、域名不存在、连接失败。
- 编码：实现 `check_url(url: str) -> dict`。
- 验收：失败 URL 不会导致程序崩溃，而是返回 `FAILED`。
- 复盘：解释 `Exception as e` 的作用和风险。

## 第 11 天：生成健康检查报告

- 知识：JSON、汇总统计、结构化结果。
- 任务：生成 `report.json`。
- 编码：实现 `generate_report(results)` 和 `save_report(report)`。
- 验收：报告包含总数、成功数、失败数、每个 URL 的详情。
- 复盘：说明如何从报告中判断系统健康程度。

## 第 12 天：命令行工具化

- 知识：`argparse`、输入输出参数、默认值。
- 任务：支持 `python main.py --input urls.txt --output report.json --timeout 3`。
- 编码：把输入文件、输出文件、超时时间都做成参数。
- 验收：修改命令行参数即可改变检测行为。
- 复盘：解释 CLI 工具和普通脚本的区别。

## 第 13 天：FastAPI 单 URL 检测接口

- 知识：FastAPI、GET 接口、查询参数、自动文档。
- 任务：实现 `/health` 和 `/check?url=...`。
- 编码：创建 `app/api.py`，复用 `check_url()`。
- 验收：访问 `http://127.0.0.1:8000/docs` 能看到接口文档。
- 复盘：解释 API 返回 JSON 的好处。

## 第 14 天：批量检测接口与测试

- 知识：POST 请求、请求体、pytest。
- 任务：实现 `/check/batch`，写一个 `generate_report()` 测试。
- 编码：整理结构为 `app/checker.py`、`app/api.py`、`tests/test_checker.py`。
- 验收：`pytest` 至少通过 1 个测试。
- 复盘：用 1 分钟讲清楚健康检查工具的功能和工程结构。
