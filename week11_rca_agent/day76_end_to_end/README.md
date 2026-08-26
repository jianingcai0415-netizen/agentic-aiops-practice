# Day 76：三场景端到端演示

## 今日目标

一次运行三个计划内场景，验证同一套 RCA 流水线能够根据不同证据输出不同根因，而不是生成换了告警名称的模板报告。

## 三个场景

1. 发布引入错误：新版本发布后短时间内错误率和对应错误日志同时升高，应提高变更回归候选。
2. 数据库连接超时：上游接口延迟只是表象，拓扑和日志指向下游数据库连接问题。
3. 下游服务变慢：Service A 的 P95 告警由等待 Service B 传播而来，应把异常下游排在 A 之前。

每个场景都通过同样的五步执行：校验告警、收集证据、分析传播、规则评分、生成报告。差异只来自输入证据，这是可重复演示的关键。

## 对应代码

- `rca_core/pipeline.py`：`run_pipeline()` 处理单告警，`run_all()` 批量运行并保存报告。
- `run_scenarios.py`：面向当天学习的三场景入口。
- `tests/test_pipeline.py`：断言三个场景的主要根因并不完全相同。
- `reports/`：保存完整 JSON，而终端只打印关键摘要。

## 运行方式

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day76_end_to_end.run_scenarios
```

也可以直接使用核心入口：

```powershell
..\.venv\Scripts\python.exe -B -m rca_core.pipeline
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_pipeline.py -q -p no:cacheprovider
```

验收时检查：终端出现三行告警摘要；`reports/` 出现三份 JSON；报告首位根因有差异；每份报告都能回指证据。

## 三分钟 Demo 讲法

先展示输入告警很薄，只包含服务、时间、指标和值；再运行命令，说明程序自动扩展时间窗口并沿拓扑收集下游证据；随后打开一份报告，从 `root_cause_hypothesis` 下钻到 `evidence_ids`；最后切换另一场景，证明系统依据证据改变结论。

## 当前局限

本地场景数量少，不能据此声称模型达到生产准确率；规则权重未经历史事故标注校准；没有真实 Trace 瀑布图和实时查询失败处理；处置动作仍是建议而非自动执行。
