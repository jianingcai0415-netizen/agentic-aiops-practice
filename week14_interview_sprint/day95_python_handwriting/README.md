# Day 95：Python 五道手写题

## 今日目标

面试时脱离 AI 完成五类 AIOps 常见基础操作。参考答案集中在 `python_practice.py`，但正确学习方式是先关闭文件自己写，再用测试比较行为。

## 五道题

1. `count_error_signatures(logs)`：只统计 ERROR/CRITICAL 的 `error_signature`。
2. `top_n_errors(logs, n)`：按次数倒序，次数相同时按签名排序，保证结果稳定。
3. `load_json_object(path)`：UTF-8 读取 JSON，并拒绝根节点为数组的输入。
4. `fetch_json(url, client, timeout)`：请求 JSON API，处理 HTTP 错误和异常；Client 通过依赖注入实现离线测试。
5. `parse_time_window(starts_at, before, after)`：解析 ISO 8601 告警时间并计算查询窗口。

## 为什么 HTTP Client 要依赖注入

若函数内部写死 `requests.get()`，单元测试必须访问真实网络，容易受 DNS、代理和服务状态影响。把 client 作为参数后，测试可以传入 `FakeClient`，精确控制 200、500 和超时行为。这也是 Agent 工具适配 Prometheus/日志平台时的重要工程习惯。

## 运行方式

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day95_python_handwriting\python_practice.py
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_week14_interview_sprint.py -k day95 -q -p no:cacheprovider
```

脚本会展示错误计数、Top N、模拟 HTTP 结果、时间窗口，以及五道题的正常/边界用例评分卡，全程不访问外网。评分器只接收已经导入的可信 callable；真实在线判题若要运行候选源码，必须额外使用受限子进程或容器沙箱，不能直接 `eval()`。

## 手写验收

- [ ] 15 分钟内写出 Counter/字典计数和稳定 Top N。
- [ ] 会使用 `Path.read_text(encoding="utf-8")` 与 `json.loads()`。
- [ ] 会用 `try/except` 把网络异常转换成结构化错误。
- [ ] 会处理 `Z` 时区并拒绝负窗口。
- [ ] 能解释为什么测试不应该依赖真实网络。

## 常见错误

- 把 INFO 日志也计入 ERROR Top N。
- 只按次数排序，导致并列结果每次顺序不同。
- `json.load` 后不检查根节点类型。
- HTTP 200 就认定业务成功，不解析业务状态。
- 使用 naive datetime 与带时区 datetime 混合比较。
