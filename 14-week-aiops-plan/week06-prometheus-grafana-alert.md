# 第 6 周：Prometheus、Grafana 与告警

## 本周目标

把第 5 周的微服务接入监控体系，理解 Prometheus 抓取指标、Grafana 展示曲线、告警规则判断异常的完整链路。

## 第 36 天：Prometheus 基础

- 知识：指标、Exporter、Pull 模型、PromQL。
- 任务：阅读 Prometheus 基本概念，写笔记。
- 编码：给 FastAPI 服务增加 `/metrics`。
- 验收：浏览器访问 `/metrics` 能看到文本格式指标。
- 复盘：解释 Prometheus 为什么是拉取模型。

## 第 37 天：应用指标埋点

- 知识：Counter、Gauge、Histogram。
- 任务：记录请求数、错误数、请求耗时。
- 编码：使用 `prometheus_client`。
- 验收：不同接口有独立指标标签。
- 复盘：说明 Counter 和 Gauge 的区别。

## 第 38 天：Docker Compose 启动 Prometheus

- 知识：Docker Compose、服务网络、配置文件。
- 任务：写 `docker-compose.yml` 和 `prometheus.yml`。
- 编码：让 Prometheus 抓取 FastAPI `/metrics`。
- 验收：Prometheus 页面能查询应用指标。
- 复盘：解释 scrape interval 的意义。

## 第 39 天：PromQL 查询

- 知识：rate、sum、histogram_quantile。
- 任务：查询 QPS、错误率、P95 延迟。
- 编码：整理常用 PromQL 到 `promql_notes.md`。
- 验收：能在 Prometheus 页面查到三类核心指标。
- 复盘：解释为什么延迟一般看 P95 而不是平均值。

## 第 40 天：Grafana 仪表盘

- 知识：Dashboard、Panel、Data Source。
- 任务：接入 Prometheus，创建服务仪表盘。
- 编码：配置 QPS、错误率、延迟、请求数图表。
- 验收：Grafana 能看到实时曲线。
- 复盘：说明 Dashboard 在排障中的作用。

## 第 41 天：告警规则

- 知识：阈值告警、持续时间、告警噪声。
- 任务：设置错误率升高或 P95 延迟过高告警。
- 编码：写 Prometheus alert rule 或记录规则。
- 验收：故障注入后能触发告警状态。
- 复盘：解释为什么告警需要持续时间条件。

## 第 42 天：监控 Demo 文档

- 知识：可观测性项目表达。
- 任务：整理截图、PromQL、启动流程。
- 编码：完善 README。
- 验收：文档包含服务启动、流量模拟、看图、触发告警四步。
- 复盘：用 3 分钟讲清楚监控链路。
