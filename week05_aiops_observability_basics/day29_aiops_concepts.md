# 第 29 天：AIOps 与可观测性基础概念笔记

## 1. 今日目标

第 29 天的目标不是写代码，而是建立 AIOps 系统的基础概念地图。

需要掌握：

```text
Metrics、Logs、Traces
Alert、Incident、RCA
告警到根因的处理流程
AIOps 与普通运维脚本的区别
Agentic AIOps 中大模型如何使用这些数据
```

一句话总结：

```text
Metrics 负责发现系统异常，Logs 负责解释异常细节，Traces 负责定位异常链路，AIOps/Agent 再把这些证据组织成告警收敛、故障判断和根因分析。
```

## 2. 可观测性三大支柱

可观测性是 AIOps 的数据基础。大模型 Agent 做推理时，不能凭空猜测，必须依赖系统暴露出来的观测数据。

| 类型 | 英文 | 数据形态 | 解决问题 | Agent 视角 |
|------|------|---------|----------|------------|
| 指标 | Metrics | 连续时间序列数字 | 系统出问题了吗？ | 心电图，用于宏观健康判断和告警触发 |
| 日志 | Logs | 离散文本记录 | 系统出了什么具体问题？ | 病历本，用于提取错误原因和上下文 |
| 链路追踪 | Traces | 跨服务调用链 | 问题发生在哪个调用环节？ | GPS，用于定位分布式系统中的慢节点或失败节点 |

### 2.1 Metrics：系统心电图

Metrics 是连续采集的数值型数据，例如：

```text
CPU 使用率
内存使用率
QPS
请求延迟
错误率
磁盘 IO
网络吞吐
```

Metrics 通常用于回答：

```text
系统现在是否健康？
某个指标是否超过阈值？
某个服务是否出现趋势异常？
```

例子：

```text
CPU 从 30% 突然上升到 95%
Latency 从 50ms 上升到 500ms
Error Rate 从 0.1% 上升到 20%
```

这些都是告警触发的直接信号。

### 2.2 Logs：系统病历本

Logs 是程序运行过程中输出的文本记录，例如：

```text
INFO request started
WARN database slow query
ERROR payment timeout
ERROR java.lang.NullPointerException
```

Logs 通常用于回答：

```text
异常发生时程序打印了什么？
具体错误码是什么？
哪个函数、哪个依赖、哪条 SQL 出了问题？
```

例子：

```text
指标告诉我们 latency 升高。
日志告诉我们原因可能是 database timeout。
```

### 2.3 Traces：系统 GPS

Traces 记录一次请求在多个服务之间的调用路径。

例如：

```text
Gateway -> Order Service -> Inventory Service -> Database
```

Traces 通常用于回答：

```text
请求卡在哪个服务？
哪个子调用耗时最高？
错误是当前服务造成的，还是下游依赖造成的？
```

例子：

```text
用户下单接口变慢。
Trace 显示 Order Service 本身耗时 20ms，但调用 Inventory Service 耗时 2s。
这说明根因更可能在 Inventory Service 或其依赖数据库。
```

## 3. Alert、Incident、RCA 的区别

### 3.1 Alert：告警

Alert 是监控系统发现某个指标、日志或检测模型违反规则后发出的通知。

例子：

```text
CPU > 90%
Error Rate > 5%
P95 Latency > 500ms
Rolling Z-score > 3
Isolation Forest 判定为异常
```

Alert 的特点：

```text
数量多
噪音大
可能重复
可能只是症状，不一定是真故障
```

### 3.2 Incident：故障

Incident 是经过确认后，对业务产生实际影响的事件。

例子：

```text
大量用户无法支付
订单接口超时
核心服务不可用
数据库连接池耗尽
```

一个 Incident 可能会触发很多 Alert。

例如：

```text
数据库死锁
  -> 订单服务 latency 升高
  -> 支付服务 error_rate 升高
  -> 网关 5xx 增加
  -> CPU 上升
  -> 线程池耗尽
```

这些告警表面上很多，但可能都来自同一个故障。

### 3.3 RCA：根因分析

RCA 是 Root Cause Analysis，目标是找到故障背后的最原始原因。

例子：

```text
现象：支付接口失败率升高。
直接原因：支付服务数据库查询超时。
根因：昨晚上线的新 SQL 缺少索引，早高峰流量下触发慢查询。
```

RCA 不只是描述现象，而是回答：

```text
为什么发生？
最初的触发点是什么？
应该如何修复？
如何避免再次发生？
```

## 4. 从告警到根因的流程

```mermaid
flowchart TD
    A["Metrics 异常<br/>CPU、Latency、Error Rate 升高"] --> B["Alert 告警触发"]
    B --> C["告警收敛<br/>去重、聚合、降噪"]
    C --> D["Incident 判断<br/>是否影响业务"]
    D --> E["查询 Logs<br/>错误码、异常栈、慢 SQL"]
    D --> F["查询 Traces<br/>调用链、慢节点、失败依赖"]
    E --> G["证据融合"]
    F --> G
    G --> H["RCA 根因分析"]
    H --> I["修复建议<br/>回滚、扩容、重启、限流、修 SQL"]
```

文字版流程：

```text
Metrics 发现异常
  -> 触发 Alert
  -> 多个 Alert 被聚合成一个 Incident
  -> 查询异常时间段 Logs
  -> 查询相关请求 Traces
  -> 融合指标、日志、链路证据
  -> 输出 RCA 根因结论和修复建议
```

## 5. Agentic AIOps 工作流

在 Agentic AIOps 中，大模型不是直接“猜原因”，而是通过工具调用收集证据。

一个典型 Agent 工作流：

```text
用户：线上订单接口变慢了，帮我看下。

Agent：
1. 调用指标查询工具，查看 latency、qps、error_rate。
2. 调用异常检测工具，确认是否偏离历史基线。
3. 调用日志查询工具，提取异常时间段的 ERROR 日志。
4. 调用链路追踪工具，找出耗时最高的下游服务。
5. 综合证据，生成 RCA 报告。
```

Agent 可使用的工具：

| 工具 | 作用 |
|---|---|
| metric_query_tool | 查询 CPU、QPS、Latency、Error Rate |
| anomaly_detector_tool | 调用 Z-score、Rolling Z-score、Isolation Forest |
| log_search_tool | 检索错误日志、异常栈、慢查询 |
| trace_query_tool | 查询请求调用链和服务依赖 |
| rca_report_tool | 生成根因分析报告 |

## 6. AIOps 与普通运维脚本的区别

| 维度 | 普通运维脚本 | AIOps |
|---|---|---|
| 决策逻辑 | 静态阈值，例如 `if cpu > 90` | 动态基线、统计模型、机器学习 |
| 数据范围 | 单指标、单机器、单脚本 | Metrics、Logs、Traces 多源融合 |
| 处理方式 | 报警后主要靠人工排查 | 自动告警收敛、异常检测、根因分析 |
| 适应能力 | 难以适应业务周期和流量变化 | 可基于历史数据学习正常模式 |
| 典型问题 | 误报多、上下文少、脚本分散 | 更关注全局关联、因果链路和自动化诊断 |

一句话区别：

```text
普通运维脚本是写死规则的报警器，AIOps 是基于数据和模型的智能诊断系统。
```

## 7. 和前 4 周项目的关系

前 4 周完成的异常检测模块，可以作为第 5 周 AIOps Demo 的底层工具。

对应关系：

| 前 4 周能力 | 第 5 周作用 |
|---|---|
| 日志分析工具 | 后续用于检索 ERROR 日志 |
| URL 健康检查工具 | 后续用于服务可用性检测 |
| pandas 指标分析 | 后续用于分析服务指标 |
| Z-score / Rolling Z-score / Isolation Forest | 后续用于告警触发和异常确认 |
| detector.py 模块化封装 | 后续可作为 Agent Tool 调用 |

第 5 周要开始做的是：

```text
用 FastAPI 写一个会产生 metrics 和 logs 的微服务 Demo。
```

只有服务真的能被请求、变慢、报错，后面的 Prometheus、日志分析和 Agent RCA 才有真实输入。

## 8. 今日验收问题

### 8.1 Metrics、Logs、Traces 分别解决什么问题？

回答：

```text
Metrics 解决“系统是否异常”的问题，适合宏观监控和告警触发。
Logs 解决“具体报了什么错”的问题，适合查看错误原因和上下文。
Traces 解决“请求卡在哪个服务或依赖”的问题，适合分布式链路定位。
```

### 8.2 Alert 和 Incident 有什么区别？

回答：

```text
Alert 是监控系统发出的告警通知，可能很多、很碎、甚至有误报。
Incident 是经过确认后真正影响业务的故障事件。
一个 Incident 可能对应很多个 Alert。
```

### 8.3 RCA 是什么？

回答：

```text
RCA 是根因分析，目标不是停留在 CPU 高、接口慢这些现象上，而是找到最初导致故障的原因，例如慢 SQL、配置错误、版本发布、下游依赖故障等。
```

### 8.4 AIOps 和普通运维脚本有什么区别？

回答：

```text
普通运维脚本通常基于静态阈值，只能处理单点问题。
AIOps 会融合指标、日志、链路追踪等多源数据，通过统计模型、机器学习和 Agent 推理进行告警收敛、异常检测和根因分析。
```

## 9. 面试表达

可以这样介绍 AIOps 基础理解：

```text
我理解 AIOps 的核心不是简单地写几个报警脚本，而是利用 Metrics、Logs、Traces 三类可观测性数据，把告警、故障和根因分析串成一个自动化工作流。

Metrics 更像系统的心电图，用来发现是否异常；Logs 是病历本，用来解释具体错误；Traces 是 GPS，用来定位分布式调用链上的问题节点。

普通运维脚本通常依赖静态阈值，容易误报，也缺少上下文；而 AIOps 更强调动态基线、多源数据融合和自动化诊断。

在 Agentic AIOps 中，大模型 Agent 可以把异常检测、日志查询、链路查询都作为工具调用，先收集证据，再生成 RCA 报告。这也是我前面封装 detector.py 的意义：让异常检测能力变成可以被 Agent 调用的独立 Tool。
```

## 10. 今日总结

第 29 天完成的是 AIOps 的概念地基。

关键结论：

```text
Metrics 负责发现异常。
Logs 负责解释异常。
Traces 负责定位异常。
Alert 是告警信号。
Incident 是真实业务故障。
RCA 是找到根因。
AIOps 的价值是把这些数据和流程自动串起来。
Agentic AIOps 的价值是让大模型基于工具调用完成自动诊断。
```
