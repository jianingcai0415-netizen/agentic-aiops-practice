# Day92 - AIOps 高频问题

## 1. 什么是 AIOps？

AIOps 是把监控指标、日志、链路、告警和运维知识结合起来，用统计、机器学习和大模型辅助发现异常、定位根因、生成建议动作的工程体系。

## 2. Metrics、Logs、Traces 分别解决什么问题？

Metrics 回答系统是否异常，Logs 回答为什么异常，Traces 回答异常发生在哪条调用链上。

## 3. 线上延迟升高怎么排查？

先看 P95/P99 延迟和错误率确认是否真实受损，再查拓扑区分上游受害者和下游根因，随后查发布记录和结构化日志，最后用 trace_id 串起完整证据链。

## 4. 为什么不能只看 CPU？

CPU 高可能是根因，也可能只是症状。数据库慢查询、下游超时、重试风暴都会间接拉高 CPU。

## 5. 为什么告警要设置 for 持续时间？

`for` 是时域过滤器，用来过滤瞬时毛刺，减少误报和告警疲劳。

## 6. Prometheus 为什么常用 pull 模型？

Prometheus 主动拉取 `/metrics`，便于服务发现、中心化控制抓取频率，也让被监控服务只负责暴露指标。

## 7. Grafana 是否存数据？

Grafana 不存业务时序数据，它是无状态可视化层，实际数据来自 Prometheus、Elasticsearch、MySQL 等 Data Source。

## 8. RCA 最怕什么？

最怕把相关性误当因果。RCA 必须用时间、空间、语义三类证据交叉验证。

## 9. 为什么先查发布？

大多数线上事故和变更相关。查发布能快速收缩搜索空间，是 SRE 排障的高 ROI 动作。

## 10. 什么是告警收敛？

把大量重复或级联告警聚合成少数 Incident，让人和 Agent 关注真正根因，而不是被 50000 条表象日志淹没。

## 11. Alert 和 Incident 的区别？

Alert 是单条监控规则或模型触发的信号；Incident 是确认对业务产生影响后的故障事件。多个 Alert 可能收敛为一个 Incident。

## 12. 为什么日志要结构化？

结构化 JSON 日志能被程序按字段检索，例如 `service`、`level`、`trace_id`、`duration_ms`。这比纯文本正则更稳定，也更适合 Agent 工具调用。

## 13. trace_id 在 RCA 中有什么价值？

trace_id 是跨服务证据主键。它能把 Service A、Service B 和数据库相关日志串成同一条请求链，减少并发日志干扰。

## 14. 为什么延迟看 P95/P99，不看平均值？

平均值会掩盖长尾慢请求。P95/P99 更能反映用户真实体验，也更容易发现下游阻塞和级联故障。

## 15. Counter 和 Gauge 的区别？

Counter 只增不减，用于请求总数、错误总数；Gauge 可增可减，用于当前并发数、内存占用、队列长度。

## 16. PromQL 中 rate() 的作用？

`rate(counter[5m])` 把累计计数转换为每秒变化率，例如 QPS 或每秒错误数。

## 17. 为什么要做日志 Top N？

告警后会有日志风暴。Top N 能把大量重复错误压缩成少数高频签名，让 Agent 优先分析爆炸半径最大的错误。

## 18. 什么是 MTTR？

MTTR 是平均恢复时间。AIOps 的目标之一是通过自动取证、告警收敛和 RCA 报告缩短 MTTR。

## 19. AIOps 和普通脚本的区别？

普通脚本多是固定阈值和单点操作；AIOps 会融合指标、日志、链路、发布、拓扑和历史知识，做概率化、证据化、自动化诊断。

## 20. 生产环境为什么不让 Agent 自动执行高危命令？

LLM 有非确定性和幻觉风险。生产系统必须通过权限隔离、白名单、审批流和 Human-in-the-loop 控制自动修复的爆炸半径。

## 可执行练习：延迟升高怎么排查

`latency_case.json` 模拟 `service_a` 的 P95 延迟与错误率同时升高，Trace 显示主要时间消耗在 `service_a -> service_b`，Service B 日志出现数据库锁超时。`latency_troubleshooting.py` 严格按 Metrics -> Traces -> Logs 的漏斗顺序输出决策过程。

在 PowerShell 中运行：

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day92_aiops_faq\latency_troubleshooting.py
```

预期关键字段：

```json
{
  "status": "investigate",
  "suspected_root": "service_b",
  "evidence_used": ["metrics", "traces", "logs"]
}
```

这里不能直接说数据库锁一定是最终根因。下一步仍需检查发布记录、具体 `trace_id`、锁持有事务和回滚前后对照。脚本的价值是把搜索空间从“整个系统”收敛到“Service B 的数据库访问链路”。

## 面试标准回答：线上延迟升高

先明确影响范围，用 P95/P99、错误率和 QPS 判断是真实业务受损还是少量毛刺；再按接口和实例拆分，找到异常起点；随后查看 Trace 关键路径，比较服务自身耗时与等待下游耗时；锁定慢节点后查询同一 `trace_id` 的结构化日志和最近发布；最后形成包含证据、备选假设和验证动作的 RCA。若证据不足，只能给下一步检查项，不能让 Agent 猜测并自动重启。

## 验收

- [ ] 能解释三个支柱分别回答 What、Where、Why。
- [ ] 能说明为什么告警服务可能只是受害者。
- [ ] 能运行脚本并读懂 `decision_steps`。
- [ ] 能主动提到时间窗口、Trace ID、最近发布和 Human-in-the-loop。
