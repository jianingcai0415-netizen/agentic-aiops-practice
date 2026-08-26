# Week 06: Prometheus、Grafana 与告警

## 本周目标

为 FastAPI 接口埋入 Counter、Gauge 和 Histogram 指标，使用 Prometheus 拉取数据、PromQL 计算黄金信号、Grafana 展示趋势，并通过告警规则验证 `Inactive -> Pending -> Firing` 状态流转。

## 核心链路

```text
FastAPI /metrics
-> Prometheus scrape + TSDB
-> PromQL rate/sum/histogram_quantile
-> Grafana Dashboard
-> Alert Rule + for duration
```

## 学习入口

| 天数 | 目录/文件 | 产出 |
| --- | --- | --- |
| Day36 | `day36_prometheus/` | `/metrics` 与 Prometheus Client |
| Day37 | `day37_service_a_metrics.py` | Counter/Gauge/Histogram 埋点 |
| Day38 | `day38_prometheus_compose/` | Docker Compose 与抓取配置 |
| Day39 | `day39_promql/` | QPS、错误率、P95/P99 查询 |
| Day40 | `day40_grafana/` | Dashboard 与 Panel 设计 |
| Day41 | `day41_alert_rules/` | 阈值、`for`、记录规则 |
| Day42 | `day42_monitoring_demo/` | 完整监控链路演示 |

## 常用入口

- FastAPI 指标：`http://127.0.0.1:8000/metrics`
- Prometheus：`http://127.0.0.1:9090`
- Grafana：`http://127.0.0.1:3000`

Docker 容器访问宿主机服务时使用 `host.docker.internal`，不能把容器内的 `127.0.0.1` 当作宿主机地址。
