# Day89：三分钟稳定项目演示

## 学习目标与前置关系

演示的重点不是打开很多网页，而是在有限时间内让观察者看见一条可复现的证据链：一条告警输入，经过固定取证，最终得到带证据和安全边界的 RCA 报告。Day89 复用 Week12 的本地 JSON 数据与 CLI，因此不依赖 Docker、Prometheus、网络或真实 LLM Key，适合投递前录屏、面试现场和离线展示。

## 演示脚本与数据流

`run_three_minute_demo.py` 做四件事：从 Week12 `data/alerts.json` 取出指定告警写入 `demo/sample_alert.json`；调用 `week12_final_project/run_demo.py`；把生成报告写入 `demo_output_report.json`；校验报告是否具有身份、根因候选、`evidence` 和 `actions` 字段，并记录命令、返回码与耗时剧本到 `demo_execution.json`。

标准告警是 `ALERT-071-002`：`service_a` 的 p95 延迟升高，但下游 `service_b` 的 SQL 锁超时、错误日志和部署变更形成更强证据。这样可自然解释级联故障：报警服务不一定是根因服务。

## 运行命令

```powershell
Set-Location C:\path\to\aiops-practice\week13_resume_readme_packaging
..\.venv\Scripts\python.exe -B .\day89_demo_materials\run_three_minute_demo.py --alert-id ALERT-071-002
```

预期输出 `Demo completed for ALERT-071-002`。随后按顺序展示：

1. `demo/sample_alert.json`：告警服务、指标、当前值与阈值；
2. `demo_output_report.json`：`root_cause_hypothesis.service`、`suspected_root_causes` 和 `evidence`；
3. Day87 的 Agent 图：为何先查拓扑、指标、发布、日志，再检索历史案例；
4. `demo_execution.json`：演示使用的命令、报告校验与小于等于 180 秒的剧本。

## 验收与常见追问

验收：CLI 返回码为 0，报告校验 `passed: true`，剧本 `total_seconds` 不超过 180。常见追问包括“为什么 service_a 报警却判 service_b”“为什么先查发布”“规则置信度是否就是因果概率”“为什么不自动回滚”。回答要回到证据：拓扑规定依赖方向，临近变更缩小搜索空间，规则分数只是透明启发式，最终动作由负责人审批。

## 当前限制

该 Demo 的输入是固定本地 JSON，不能代表线上实时吞吐、跨集群时钟偏差或真实告警风暴。它证明的是 RCA 流程可复现，不证明模型已经具备生产环境的准确率或自动修复能力。
