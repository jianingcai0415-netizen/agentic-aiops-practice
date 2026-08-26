# Day 41 - Prometheus 告警规则复盘

## 1. 本日目标

第 41 天的核心是把第 37 天埋点得到的 `aiops_*` 指标、第 39 天整理的 PromQL 查询、第 40 天 Grafana 可视化思路，进一步升级成 Prometheus 告警规则。

本日完成的是一个本地告警闭环：

```text
FastAPI /metrics -> Prometheus scrape -> recording rules -> alert rules -> Alerts 页面观察状态
```

这一步对应 AIOps 实习中的关键能力：不只是能看图，还要能把指标转化成可触发诊断流程的事件。

## 2. 当前文件职责

`docker-compose.yml`

用于启动 Prometheus 容器，并把本目录下的 `prometheus.yml` 和 `rules.yml` 挂载进容器。

`prometheus.yml`

定义 Prometheus 的抓取配置：

- `scrape_interval: 15s`：每 15 秒抓取一次指标。
- `evaluation_interval: 15s`：每 15 秒评估一次告警规则。
- `rule_files`：加载 `/etc/prometheus/rules.yml`。
- `fastapi_service_a`：通过 `host.docker.internal:8000/metrics` 抓取本机 FastAPI 服务。

`rules.yml`

定义两类规则：

- `recording rules`：把常用、较重的 PromQL 预先计算成新指标。
- `alert rules`：基于阈值和持续时间判断是否触发告警。

## 3. Recording Rules 核心理解

Recording Rule 的作用是“提前算好常用指标”，避免每次查询或告警时重复执行复杂 PromQL。

本日主要记录了这些派生指标：

```promql
service_a:http_requests:rate1m
```

含义：Service A 每个接口过去 1 分钟的请求速率。

```promql
service_a:http_error_ratio:rate1m
```

含义：Service A 每个接口过去 1 分钟的 HTTP 5xx 错误比例。

```promql
service_a:http_request_duration_seconds:p95_rate1m
```

含义：Service A 每个接口过去 1 分钟的 P95 延迟。

面试表达可以这样说：

> Recording Rule 是 Prometheus 中的预计算机制。对于错误率、P95 延迟这类需要频繁查询的指标，我会提前用规则固化成新的时间序列，从而降低查询和告警评估成本。

## 4. Alert Rules 核心理解

本日配置了 5 类告警：

| 告警名 | 触发条件 | AIOps 含义 |
| --- | --- | --- |
| `ServiceADown` | Prometheus 连续抓不到 Service A | 服务不可达或 `/metrics` 不可用 |
| `ServiceAHighHTTPErrorRate` | `/api/order` HTTP 5xx 错误率超过 10% | 真实服务端错误变多 |
| `ServiceAHighP95Latency` | `/api/order` P95 延迟超过 1 秒 | 用户侧长尾延迟恶化 |
| `ServiceAHighBusinessFailureRate` | 业务失败比例超过 10% | HTTP 200 但业务失败 |
| `ServiceATooManyInProgressRequests` | 处理中请求数持续超过 3 | 服务阻塞或并发积压 |

这里要特别区分：

- HTTP 500 是协议层失败，会进入 `aiops_http_errors_total`。
- HTTP 200 但 `order_status=failed` 是业务层失败，会进入 `aiops_business_failures_total`。

这是你之前遇到“为什么 HTTP=200 但未成功”的延续：AIOps 不能只看状态码，还要看业务语义。

## 5. `for: 1m` 的意义

`for: 1m` 是本日最重要的工程点。

如果没有 `for`，指标只要一瞬间越线就会报警，极易造成告警风暴。加入 `for: 1m` 后，Prometheus 会经历三种状态：

```text
Inactive -> Pending -> Firing
```

- `Inactive`：当前没有持续越线。
- `Pending`：已经越线，但还在观察期。
- `Firing`：连续 1 分钟都越线，正式触发告警。

面试表达可以这样说：

> `for` 本质上是时间维度上的去噪机制，用来过滤瞬时毛刺。它能降低误报率，避免把无害的网络抖动推给人或大模型 Agent。

## 6. 运行与验收

终端 1：启动 FastAPI 服务。

```powershell
cd C:\path\to\aiops-practice
.\.venv\Scripts\python.exe -m uvicorn week06_prometheus_grafana_alert.day37_service_a_metrics:app --host 0.0.0.0 --port 8000
```

终端 2：启动 Prometheus。

```powershell
cd C:\path\to\aiops-practice\week06_prometheus_grafana_alert\day41_alert_rules
docker compose up -d
```

浏览器查看抓取状态：

```text
http://127.0.0.1:9090/targets
```

浏览器查看规则加载：

```text
http://127.0.0.1:9090/rules
```

浏览器查看告警状态：

```text
http://127.0.0.1:9090/alerts
```

## 7. 制造告警流量

终端 3：制造 HTTP 500 错误。

```powershell
$end = (Get-Date).AddSeconds(120)

while ((Get-Date) -lt $end) {
    try {
        Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?force_http_error=true" -UseBasicParsing | Out-Null
    } catch {
        Write-Host "expected 500"
    }

    Start-Sleep -Milliseconds 500
}
```

终端 3：制造 P95 延迟升高。

```powershell
$end = (Get-Date).AddSeconds(120)

while ((Get-Date) -lt $end) {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_slow=true" -UseBasicParsing | Out-Null
    Start-Sleep -Milliseconds 300
}
```

终端 3：制造业务失败。

```powershell
$end = (Get-Date).AddSeconds(120)

while ((Get-Date) -lt $end) {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_fail=true" -UseBasicParsing | Out-Null
    Start-Sleep -Milliseconds 500
}
```

## 8. 本日面试复盘

第 41 天可以这样总结：

> 我把前面已经完成的 FastAPI 指标埋点、PromQL 查询和 Grafana 可视化进一步接入 Prometheus 告警系统。核心做法是用 Recording Rules 预计算 QPS、错误率和 P95 延迟，再用 Alert Rules 对这些指标进行阈值判断，并通过 `for` 持续时间过滤瞬时毛刺。这样得到的告警不只是页面上的红色提示，而是未来 Agentic AIOps 系统可以消费的事件入口。Agent 收到 Firing 告警后，可以继续查询 Metrics、Logs 和 Traces，完成自动根因分析。

本日最重要的工程结论：

- 告警不是简单的 `if 指标 > 阈值`，还必须考虑持续时间。
- `for` 能降低误报，是告警收敛的第一道防线。
- Recording Rule 能降低复杂 PromQL 的重复计算成本。
- AIOps Agent 不应该被瞬时毛刺频繁唤醒，而应该消费更稳定、更有排查价值的 Firing 事件。
