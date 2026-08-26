# Day 36 Prometheus 基础笔记

第 36 天的目标是从第 5 周的 FastAPI 微服务 Demo 过渡到真正的监控体系。第 5 周我们已经有了日志、trace_id、故障注入和压测脚本；第 6 周开始，要让服务把可被 Prometheus 抓取的指标暴露出来。

## 1. Metrics 是什么

Metrics 是随时间变化的数值型观测数据。它回答的问题是：

```text
系统现在健康吗？
请求量有没有上升？
错误率有没有升高？
延迟是不是变大了？
```

和 Logs 不同，Metrics 不是一条条文本事件，而是连续的时间序列。

一个 Prometheus 指标通常由三部分组成：

```text
metric_name{label_name="label_value"} value
```

例如：

```text
aiops_service_health_status{service="service_a"} 1.0
```

含义是：

```text
指标名：aiops_service_health_status
标签：service="service_a"
数值：1.0
```

在 AIOps 中，Metrics 是告警和异常检测最重要的数据来源。日志能解释细节，但通常是指标先告诉你“系统出问题了”。

## 2. Exporter 是什么

Exporter 是“把系统状态翻译成 Prometheus 指标格式”的组件。

常见情况有两种：

```text
应用自己暴露 /metrics
独立 exporter 采集外部系统状态再暴露 /metrics
```

本日代码采用第一种方式：FastAPI 服务自己提供 `/metrics`。

真实生产中常见 exporter：

| Exporter | 作用 |
| --- | --- |
| Node Exporter | 暴露机器 CPU、内存、磁盘、网络指标 |
| MySQL Exporter | 暴露 MySQL 连接数、查询、慢查询等指标 |
| Redis Exporter | 暴露 Redis 命中率、连接数、内存使用等指标 |
| Blackbox Exporter | 从外部探测 HTTP、TCP、DNS 是否可用 |

你本周写的 FastAPI `/metrics`，本质上就是一个应用级 exporter。

## 3. Prometheus Pull 模型

Prometheus 默认采用 Pull 模型。

也就是说，不是应用主动把指标推给 Prometheus，而是 Prometheus 按固定间隔主动请求应用的 `/metrics`。

流程是：

```text
Prometheus -> HTTP GET /metrics -> FastAPI 服务返回文本格式指标
```

为什么 Pull 模型适合微服务监控：

1. Prometheus 掌握采集节奏，可以统一设置 scrape interval。
2. Prometheus 能主动判断目标服务是否存活，如果抓不到指标，说明服务可能异常。
3. 服务端只需要暴露 `/metrics`，不需要知道 Prometheus 在哪里。
4. 在 Kubernetes 等环境里，Prometheus 可以结合服务发现自动找到新的实例。
5. 拉取失败本身就是一个监控信号。

它的局限是：

1. Prometheus 必须能访问到目标服务。
2. 对短生命周期任务不够友好。
3. 跨网络边界时需要额外配置。

对于短任务，Prometheus 生态通常会用 Pushgateway 补充，但常规在线服务仍然优先使用 Pull。

## 4. PromQL 是什么

PromQL 是 Prometheus 的查询语言。它用于从时间序列指标中计算业务关心的监控结果。

第 36 天只需要建立感性认识：

```promql
up
```

查看 Prometheus 是否成功抓取目标。

```promql
aiops_service_health_status
```

查看服务健康状态。

后续第 39 天会重点学习：

```promql
rate(http_requests_total[5m])
```

计算过去 5 分钟的 QPS。

```promql
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

计算错误率。

```promql
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
```

计算 P95 延迟。

## 5. 第 36 天代码为什么只做最小指标

第 36 天计划要求是：

```text
给 FastAPI 服务增加 /metrics
浏览器访问 /metrics 能看到文本格式指标
解释 Prometheus 为什么是拉取模型
```

所以今天只暴露最小可用指标：

```text
aiops_service_info
aiops_service_health_status
python_info
process_*
gc_*
```

其中 `python_info`、`process_*`、`gc_*` 是 `prometheus_client` 自动提供的 Python 运行时指标。

第 37 天再系统加入：

```text
Counter：请求总数
Gauge：当前状态值
Histogram：请求耗时分布
```

这样学习路径更清楚：先能看到指标，再学习如何设计指标。

## 6. 和第 5 周项目的关系

第 5 周我们已经完成：

```text
Service A -> Service B
故障注入
结构化日志
trace_id
并发压测
```

第 6 周要做的是把这些现象转成可查询、可画图、可告警的 Metrics：

```text
日志：适合解释一次请求发生了什么
指标：适合观察一段时间内趋势是否异常
链路：适合定位问题传播路径
```

未来 Agentic AIOps 的诊断链路会变成：

```text
Prometheus 指标触发告警
-> Agent 查询相关指标曲线
-> Agent 根据 trace_id 或时间窗口检索日志
-> Agent 结合服务拓扑判断根因
-> Agent 输出 RCA 报告和建议动作
```

## 7. 面试表达

可以这样讲：

```text
我在第 6 周开始把前面写的 FastAPI 微服务接入 Prometheus 监控体系。第 36 天先完成最小闭环：应用自身暴露 /metrics 接口，Prometheus 或浏览器可以通过 HTTP 拉取文本格式指标。这里我暴露了服务元信息和健康状态指标，同时 prometheus_client 会自动暴露 Python 运行时、进程和 GC 指标。

我理解 Prometheus 的核心是 Pull 模型，也就是由 Prometheus 定期抓取服务的 /metrics，而不是服务主动上报。这样做的优势是采集节奏集中控制、目标是否可达本身就是监控信号，并且更适合 Kubernetes 这类动态服务发现环境。

这个基础会为后续的 Counter、Gauge、Histogram、PromQL、Grafana Dashboard 和告警规则打底。对于 AIOps Agent 来说，Prometheus 指标负责发现异常趋势，日志负责解释局部细节，trace_id 和服务拓扑负责定位故障传播路径。
```
