# Day 36: Prometheus 基础与 FastAPI /metrics

本目录对应第 6 周第 1 天任务：理解 Prometheus 的基本概念，并给 FastAPI 服务增加 `/metrics` 指标接口。

## 今日验收目标

来自原计划：

- 知识：指标、Exporter、Pull 模型、PromQL。
- 任务：阅读 Prometheus 基本概念，写笔记。
- 编码：给 FastAPI 服务增加 `/metrics`。
- 验收：浏览器访问 `/metrics` 能看到文本格式指标。
- 复盘：解释 Prometheus 为什么是拉取模型。

本目录文件：

```text
day36_prometheus/
├── README.md
├── day36_service_a_metrics.py
├── prometheus_basics_notes.md
└── requirements_day36.txt
```

## 安装依赖

从项目根目录执行：

```powershell
cd C:\path\to\aiops-practice
.\.venv\Scripts\python.exe -m pip install -r .\week06_prometheus_grafana_alert\day36_prometheus\requirements_day36.txt
```

也可以只安装新增依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install prometheus-client
```

## 启动服务

```powershell
cd C:\path\to\aiops-practice
.\.venv\Scripts\python.exe -m uvicorn week06_prometheus_grafana_alert.day36_prometheus.day36_service_a_metrics:app --reload --port 8000
```

启动后访问：

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/api/order
http://127.0.0.1:8000/metrics
```

## /metrics 应该看到什么

访问：

```text
http://127.0.0.1:8000/metrics
```

浏览器里应该看到纯文本格式指标，而不是 JSON。

你应该能看到类似内容：

```text
# HELP python_info Python platform information
# TYPE python_info gauge
python_info{implementation="CPython",major="3",minor="...",patchlevel="...",version="..."} 1.0

# HELP aiops_service_info Static service metadata exposed for Prometheus.
# TYPE aiops_service_info gauge
aiops_service_info{service="service_a",version="day36"} 1.0

# HELP aiops_service_health_status Service health status. 1 means healthy, 0 means unhealthy.
# TYPE aiops_service_health_status gauge
aiops_service_health_status{service="service_a"} 1.0
```

重点不是这些数字多复杂，而是你已经完成了 Prometheus 的第一步：

```text
应用暴露 /metrics -> 外部系统可以抓取指标 -> 后续 Prometheus 可以定期采集
```

## 代码结构说明

核心代码在：

```text
day36_service_a_metrics.py
```

关键部分：

```python
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest
from starlette.responses import Response
```

这三项分别负责：

| 对象 | 作用 |
| --- | --- |
| `Gauge` | 创建一个可以上升也可以下降的指标 |
| `generate_latest()` | 把当前所有指标转成 Prometheus 文本格式 |
| `CONTENT_TYPE_LATEST` | 告诉客户端这是 Prometheus 指标格式 |

自定义指标：

```python
service_info = Gauge(
    "aiops_service_info",
    "Static service metadata exposed for Prometheus.",
    ["service", "version"],
)
```

这表示：

```text
指标名：aiops_service_info
标签：service, version
含义：暴露当前服务的元信息
```

指标赋值：

```python
service_info.labels(
    service=SERVICE_NAME,
    version=SERVICE_VERSION,
).set(1)
```

Prometheus 指标最终会变成：

```text
aiops_service_info{service="service_a",version="day36"} 1.0
```

`/metrics` 接口：

```python
@app.get("/metrics")
def metrics() -> Response:
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
```

这就是今天代码的核心：把 Python 进程里的指标导出成 Prometheus 能读取的文本。

## 为什么 Prometheus 使用 Pull 模型

Prometheus 的核心采集方式是：

```text
Prometheus 主动请求应用的 /metrics
```

而不是：

```text
应用主动把指标推给 Prometheus
```

Pull 模型的优势：

- Prometheus 可以统一控制抓取频率，例如每 15 秒抓一次。
- 如果某个服务抓不到，Prometheus 立刻知道这个服务可能不可达。
- 应用只需要暴露 `/metrics`，不需要知道 Prometheus 的地址。
- 更适合 Kubernetes 这类实例经常变化的环境。
- 抓取失败本身也是一种故障信号。

一句话总结：

```text
Pull 模型让监控系统主动掌握采集节奏，也让“服务是否可达”变成可观测对象。
```

## 和第 5 周的衔接

第 5 周你已经完成：

```text
FastAPI Service A
FastAPI Service B
服务 A 调用服务 B
故障注入
结构化日志
并发压测
```

第 6 周开始进入监控体系：

```text
第 36 天：服务暴露 /metrics
第 37 天：记录 Counter / Gauge / Histogram
第 38 天：Prometheus 抓取指标
第 39 天：PromQL 查询 QPS / 错误率 / P95
第 40 天：Grafana Dashboard
第 41 天：告警规则
第 42 天：整理监控 Demo
```

第 36 天是地基：先让服务“说出自己的指标”。

## 今日复盘答案

面试官问：“Prometheus 为什么是 Pull 模型？”

可以这样回答：

```text
Prometheus 默认采用 Pull 模型，由 Prometheus 定期访问每个服务的 /metrics 接口来抓取指标。这样做的好处是采集节奏由监控系统统一控制，服务端只需要暴露指标，不需要关心 Prometheus 部署在哪里。同时，如果 Prometheus 抓不到某个目标，这个失败本身就说明服务可能不可达，可以直接作为监控信号。在 Kubernetes 等动态环境中，Prometheus 还能结合服务发现自动发现实例并拉取指标，所以 Pull 模型非常适合微服务监控。
```

## 今天不要急着做什么

今天不用急着写复杂 PromQL，也不用急着搭 Grafana。

你只要确保：

```text
/metrics 能访问
能看懂 Prometheus 文本格式
能解释 Exporter 和 Pull 模型
知道第 37 天要继续补 Counter、Gauge、Histogram
```

这一天就合格了。
