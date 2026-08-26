# Week 02: 服务健康检查器

## 本周目标

使用 Python、Requests 和 FastAPI 构建可复用的 HTTP 健康检查能力，理解超时、连接失败、批量探活、API 数据契约和自动化测试。

## 核心能力

- 单目标探活：记录 HTTP 状态码、成功状态和响应耗时。
- 防御性网络调用：处理 Timeout、ConnectionError 和其他请求异常。
- 批量检查：从目标列表生成 `total_count`、`success_count`、`failed_count` 汇总。
- FastAPI 封装：提供单目标与批量检查接口。
- Pytest 验证：对报告统计和错误分支做自动化断言。

## 目录与运行

每日代码位于 `day08_requests` 到 `day14_tests`。从仓库根目录运行测试：

```powershell
.\.venv\Scripts\python.exe -m pytest .\week02_health_checker\day14_tests -q
```

启动最终 FastAPI 应用：

```powershell
.\.venv\Scripts\python.exe -m uvicorn week02_health_checker.day14_app.api:app --reload --port 8000
```

启动后可访问 `http://127.0.0.1:8000/docs` 检查接口契约。

## AIOps 关联

健康检查是可观测性的最小主动探针。它回答“目标当前能否提供服务”，但不能单独解释根因；后续需要结合指标、日志、链路和发布记录完成诊断。
