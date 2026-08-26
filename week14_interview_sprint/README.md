# Week 14：面试冲刺与最终验收

## 本周定位

第 14 周不是再背一遍理论，而是把前 13 周的代码转换成三种可验证能力：能回答系统问题、能现场写出基础 Python、能用仓库证据讲清项目边界。每一天都包含可执行练习，避免形成“README 会背，代码跑不出来”的断层。

公共实现位于 `interview_tools/`：24 题结构化题库、完整混淆矩阵评估、Agent 安全与证据评分、可信 callable 手写题运行器、四维模拟面试 rubric、简历声明内容校验和 14 周能力覆盖审计。每日脚本是这些能力的独立演示入口，而不是另写一套互相漂移的逻辑。

## 学习主线

```text
Day92 可观测性与 RCA 问答 + 延迟排障决策器
  -> Day93 异常检测问答 + 三算法固定数据对比
  -> Day94 Agent/RAG 问答 + 工具序列与证据边界校验
  -> Day95 五道 Python 手写题 + 离线可测 HTTP 依赖注入
  -> Day96 十分钟模拟面试 + 结构化评分卡
  -> Day97 简历声明与仓库证据一致性检查
  -> Day98 文件/能力/跨周证据总审计
```

## 目录与产物

| 天数 | 可执行文件 | 主要产物 |
|---|---|---|
| 92 | `latency_troubleshooting.py` | 基于 Metrics/Traces/Logs 的延迟排查结果 |
| 93 | `anomaly_review.py` | Global/Rolling Z-score 与 Isolation Forest 对比 |
| 94 | `agent_practice.py` | 固定工具顺序和未知服务防幻觉校验 |
| 95 | `python_practice.py` | 五道手写题参考实现 |
| 96 | `score_interview.py` | 模拟面试分数与下一轮补强项 |
| 97 | `check_resume_claims.py` | 简历表述的证据路径审计 |
| 98 | `readiness_audit.py` | 最终掌握项、缺口和下一阶段计划 |

## 一次性运行测试

在项目根目录的 PowerShell 中：

```powershell
cd .\week14_interview_sprint
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider
```

逐日运行：

```powershell
..\.venv\Scripts\python.exe -B .\day92_aiops_faq\latency_troubleshooting.py
..\.venv\Scripts\python.exe -B .\day93_anomaly_detection_faq\anomaly_review.py
..\.venv\Scripts\python.exe -B .\day94_llm_agent_faq\agent_practice.py
..\.venv\Scripts\python.exe -B .\day95_python_handwriting\python_practice.py
..\.venv\Scripts\python.exe -B .\day96_mock_interview\score_interview.py
..\.venv\Scripts\python.exe -B .\day97_resume_final\check_resume_claims.py
..\.venv\Scripts\python.exe -B .\day98_final_review\readiness_audit.py
```

这些都是终端命令，不需要先启动网页。第 92–98 天默认不依赖网络、Docker 或付费 LLM API。

## 项目讲述主线

```text
FastAPI 微服务产生 Metrics / Logs / Traces
-> Prometheus 与异常检测识别症状
-> Alert 提供时间、服务和严重度锚点
-> Agent 查询 Topology / Metrics / Deployments / Logs / RAG
-> 规则或受约束 LLM 基于证据形成 RCA
-> 人类核验证据并审批高风险处置
```

## 必须主动说明的边界

- 本项目的本地 JSON 是可重复 Demo，不是假装接入真实生产集群。
- RCA 规则分数用于候选排序，不是经过统计校准的正确概率。
- LLM 负责语义总结，不负责生成事实；工具结果才是 Ground Truth。
- 自动修复没有开放高危权限，回滚、重启和扩容必须有人类审批。
- 简历不写无法从代码、测试或文档验证的线上性能数据。

## 最终验收

- [ ] 全部 Week 14 测试通过。
- [ ] 七个脚本均可直接运行并生成结构化结果。
- [ ] 能在 10 分钟内讲清项目背景、架构、难点、验证和不足。
- [ ] 简历中的每项技术声明都能指向真实仓库文件。
- [ ] Day 98 报告没有缺失目录、必需文件和跨周证据。
