# Day 77：第 11 周复盘

## 本周闭环

本周把此前分散的查询能力升级为一条 evidence-first RCA 流水线：Alert 提供时间和空间锚点；Topology 划定搜索范围；Metrics 量化异常；Logs 提供语义指纹；Deployments 提供变更线索；历史案例提供经过验证的参考；规则引擎对候选排序；报告层保存引用和人工动作。

## 一键复习

在 PowerShell 中运行：

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day77_week_review.review_demo
..\.venv\Scripts\python.exe -B -m pytest .\tests -q -p no:cacheprovider
```

`review_demo` 会运行全部场景并打印首位根因；pytest 负责验证 Schema、规则、拓扑、证据、报告和每日入口。

## 五分钟项目表达

1. 背景：静态告警只能说明症状，微服务级联故障会让上游服务替下游背锅。
2. 目标：构建先取证、后推断、结论可审计的 RCA Agent。
3. 架构：以告警为锚点，查询 Metrics、Logs、Deployments、Topology 和历史案例，统一为 evidence items。
4. 推理：使用确定规则完成阈值、时间和依赖判断，输出多个候选及分数。
5. 结果：三个不同场景能产生不同根因排序，报告中的每个结论都能回指证据。
6. 边界：本地数据用于复现，分数不是概率，不执行自动修复，后续可替换为真实平台 Adapter 和受约束 LLM 总结层。

## 高频追问

### 为什么不直接让 LLM 看所有日志？

日志量会撑爆上下文，且 LLM 不擅长精确统计。系统先用代码按时间、服务和级别过滤，并聚合 Top N，再把高信号证据交给推理层。

### 为什么最近发布不能直接定为根因？

时间先后只代表相关性。仍需版本对应错误签名、回滚实验或 Trace/日志证据才能建立更强因果关系。

### 如何判断上游是受害者？

检查真实依赖边；对齐同一时间线上的上下游延迟和错误率；查看 Trace 中等待下游的 Span 占比；确认下游是否出现更具体的 ERROR。

### 如果证据源缺失怎么办？

记录 `no_data` 并降低置信度，继续使用剩余来源。不能把“没查到”解释成“系统正常”，也不能让单个查询失败导致整个诊断任务退出。

## 自检清单

- [ ] 能画出 Alert 到 RCA Report 的数据流。
- [ ] 能解释规则分数与概率的区别。
- [ ] 能从候选结论找到 evidence ID。
- [ ] 能说明拓扑如何降低搜索空间和幻觉。
- [ ] 能指出至少三项生产化改进，而不夸大当前 Demo。
