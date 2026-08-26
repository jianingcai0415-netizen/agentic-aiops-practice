# Day 42 - 微服务监控 Demo 汇总

## 1. 项目定位

本 Demo 是一个面向 Agentic AIOps 实习准备的微服务可观测性闭环项目。

它把第 36 天到第 41 天完成的内容串成了一条完整链路：

```text
FastAPI 业务服务
-> Prometheus Client 指标埋点
-> /metrics 暴露指标
-> Prometheus 定时抓取
-> PromQL 聚合查询
-> Grafana 可视化大盘
-> Prometheus Alert Rules 触发告警
```

本项目不是单纯展示代码，而是验证一个 AIOps 系统是否具备“发现异常、观察异常、触发告警、支撑 RCA”的基础能力。

## 2. 本周链路回顾

| 天数 | 核心内容 | 工程产物 |
| --- | --- | --- |
| Day 36 | Prometheus 基础 | FastAPI 暴露 `/metrics` |
| Day 37 | 应用指标埋点 | Counter / Gauge / Histogram |
| Day 38 | Docker Compose 启动 Prometheus | `docker-compose.yml` / `prometheus.yml` |
| Day 39 | PromQL 查询 | QPS、错误率、P95 延迟 |
| Day 40 | Grafana 仪表盘 | Dashboard / Panel / Data Source |
| Day 41 | 告警规则 | Recording Rules / Alert Rules |
| Day 42 | Demo 汇总表达 | 启动、流量、看图、告警闭环文档 |

## 3. 系统架构

```text
[User / Load Test]
        |
        v
[FastAPI Service A : 8000]
        |
        v
[/metrics]
        |
        v
[Prometheus : 9090]
        |
        +--> [PromQL Query]
        |
        +--> [Alert Rules]
        |
        v
[Grafana : 3000]
```

核心思想：

- FastAPI 负责产生业务流量和指标。
- Prometheus 负责抓取、存储、查询和告警评估。
- Grafana 负责把 Prometheus 中的数据渲染成监控大盘。
- Alert Rules 负责把异常曲线转化成可被人或 Agent 消费的告警事件。

## 4. 第一步：服务启动

### 4.1 启动 FastAPI

在终端输入：

```powershell
cd C:\path\to\aiops-practice

.\.venv\Scripts\python.exe -m uvicorn week06_prometheus_grafana_alert.day37_service_a_metrics:app --host 0.0.0.0 --port 8000
```

浏览器检查：

```text
http://127.0.0.1:8000/health
```

再检查指标接口：

```text
http://127.0.0.1:8000/metrics
```

如果能看到 `aiops_http_requests_total`、`aiops_http_request_duration_seconds_bucket` 等指标，说明应用埋点生效。

### 4.2 启动 Prometheus

在终端输入：

```powershell
cd C:\path\to\aiops-practice\week06_prometheus_grafana_alert\day41_alert_rules

docker compose up -d
```

浏览器访问：

```text
http://127.0.0.1:9090/targets
```

验收标准：

```text
fastapi_service_a -> UP
```

### 4.3 启动 Grafana

如果使用 Day 40 的 Grafana 配置，在终端输入：

```powershell
cd C:\path\to\aiops-practice\week06_prometheus_grafana_alert\day40_grafana

docker compose up -d
```

浏览器访问：

```text
http://127.0.0.1:3000
```

Grafana Data Source 应连接到 Prometheus。

## 5. 第二步：流量模拟与异常注入

没有流量就没有曲线。监控系统是被动观察系统行为的，如果没有请求进入，Counter 不会增加，Histogram 不会记录耗时，Grafana 上也不会出现明显波动。

### 5.1 正常流量

终端输入：

```powershell
$end = (Get-Date).AddSeconds(60)

while ((Get-Date) -lt $end) {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing | Out-Null
    Start-Sleep -Milliseconds 300
}
```

预期现象：

- QPS 曲线开始上升。
- HTTP 200 请求数增加。
- P95 延迟保持较低。

### 5.2 注入 HTTP 500

终端输入：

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

预期现象：

- HTTP 5xx 数量增加。
- 错误率曲线上升。
- Prometheus Alerts 页面中对应告警从 `Inactive` 进入 `Pending`，持续满足条件后进入 `Firing`。

### 5.3 注入高延迟

终端输入：

```powershell
$end = (Get-Date).AddSeconds(120)

while ((Get-Date) -lt $end) {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_slow=true" -UseBasicParsing | Out-Null
    Start-Sleep -Milliseconds 300
}
```

预期现象：

- P95 延迟明显升高。
- Grafana 延迟面板出现突刺或持续抬升。
- 如果超过规则阈值并持续 1 分钟，延迟告警会进入 `Firing`。

### 5.4 注入业务失败

终端输入：

```powershell
$end = (Get-Date).AddSeconds(120)

while ((Get-Date) -lt $end) {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_fail=true" -UseBasicParsing | Out-Null
    Start-Sleep -Milliseconds 500
}
```

注意：

这里 HTTP 状态码仍然可能是 200，但业务字段 `order_status` 是 `failed`。

这说明：

```text
HTTP 成功 != 业务成功
```

AIOps 不能只看协议层状态码，也要看业务语义指标。

## 6. 第三步：PromQL 与看图

### 6.1 QPS 查询

在 Prometheus 页面输入：

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a"}[1m])
)
```

含义：

查看每个接口过去 1 分钟的请求速率。

### 6.2 HTTP 5xx 错误率

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[1m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[1m]))
```

含义：

查看 HTTP 协议层错误比例。

### 6.3 业务失败率

```promql
sum(rate(aiops_business_failures_total{service="service_a"}[1m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[1m]))
```

含义：

查看 HTTP 200 但业务失败的比例。

### 6.4 P95 延迟

```promql
histogram_quantile(
  0.95,
  sum by (endpoint, le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a"}[1m])
  )
)
```

含义：

查看 95% 请求的延迟上界。

为什么看 P95 而不是平均值：

平均值会掩盖少数慢请求；P95 更能反映真实用户体验中的长尾延迟问题。

## 7. 第四步：触发告警

浏览器访问：

```text
http://127.0.0.1:9090/alerts
```

观察三种状态：

| 状态 | 含义 |
| --- | --- |
| `Inactive` | 当前未触发 |
| `Pending` | 已越线，但还没持续足够久 |
| `Firing` | 持续越线，正式告警 |

本项目中 `for: 1m` 的意义：

```text
过滤瞬时毛刺，降低误报率。
```

如果没有 `for`，短暂网络抖动也会立刻报警，容易造成告警风暴。

## 8. 建议截图清单

建议把截图放在：

```text
day42_monitoring_demo/screenshots/
```

推荐截图：

```text
01_fastapi_metrics.png
02_prometheus_targets_up.png
03_prometheus_qps_query.png
04_grafana_dashboard.png
05_alert_pending.png
06_alert_firing.png
```

README 中可以这样引用：

```markdown
![Prometheus Targets](./screenshots/02_prometheus_targets_up.png)
![Grafana Dashboard](./screenshots/04_grafana_dashboard.png)
![Alert Firing](./screenshots/06_alert_firing.png)
```

## 9. 三分钟讲解稿

这套监控链路是一个标准的微服务可观测性 Demo，核心目标是把黑盒运行的 FastAPI 服务转化成可被机器分析的白盒系统。

首先，在数据产生层，我使用 Prometheus Client 对 FastAPI 服务进行了指标埋点。每一次 HTTP 请求都会经过中间件，被记录为 Counter、Gauge 和 Histogram 三类时序指标。其中 Counter 用来记录请求总数和错误总数，Gauge 用来记录当前正在处理的请求数，Histogram 用来记录请求耗时分布，并支撑后续计算 P95 延迟。

然后，在数据采集层，Prometheus 通过 Pull 模型每 15 秒主动抓取 `/metrics` 接口，并把这些指标写入自己的时间序列数据库。相比 Push 模型，Pull 模型更适合云原生环境，因为 Prometheus 可以通过 targets 页面直接判断服务是否存活，也能统一控制抓取频率。

接着，在分析与展示层，我使用 PromQL 对原始指标进行聚合。例如用 `rate()` 把只增不减的 Counter 转换成 QPS，用 `sum by endpoint` 按接口聚合，用 `histogram_quantile()` 从 Histogram bucket 中计算 P95 延迟。Grafana 则负责把这些查询结果展示成 Dashboard，让人能直观看到流量、错误率和延迟变化。

最后，在检测层，我配置了 Prometheus Recording Rules 和 Alert Rules。Recording Rules 用于预计算错误率和 P95 延迟，减少重复查询成本；Alert Rules 则基于阈值和 `for` 持续时间判断异常是否成立。当错误率或 P95 延迟持续超过阈值时，告警会从 Inactive 进入 Pending，最终变成 Firing。

通过这个 Demo，我理解到 AIOps 的核心不是简单写一个 `if cpu > 90` 的脚本，而是构建完整的数据闭环：先采集可信指标，再通过 PromQL 提取异常特征，最后把稳定的告警事件交给人或大模型 Agent 做根因分析。后续如果接入 Logs 和 Traces，这套链路就可以进一步扩展成真正的 Agentic RCA 系统。

## 10. 面试重点总结

可以重点讲这几句话：

- Metrics 负责发现症状，Logs 负责解释原因，Traces 负责定位链路。
- Counter 不能直接看绝对值，要用 `rate()` 转成单位时间速率。
- 延迟不能只看平均值，要重点看 P95 / P99。
- 告警必须加 `for` 持续时间，否则容易被瞬时毛刺触发。
- HTTP 200 不代表业务成功，业务失败需要单独埋点。
- Grafana 是人类观察入口，Prometheus Alert 是机器决策入口。
- Agentic AIOps 的价值在于把 Metrics、Logs、Traces 转化成 RCA 结论和自动化动作。

## 11. 附录：可选自动化演示脚本

如果想少敲一些循环请求命令，可以额外创建一个 `demo_traffic.ps1`。这个脚本不是必须文件，但适合演示时快速切换正常流量、高延迟、HTTP 500 和业务失败四种模式。

```powershell
param(
    [string]$Mode = "normal",
    [int]$Seconds = 60,
    [int]$SleepMs = 300
)

$baseUrl = "http://127.0.0.1:8000/api/order"

if ($Mode -eq "normal") {
    $url = $baseUrl
} elseif ($Mode -eq "slow") {
    $url = "$baseUrl?simulate_slow=true"
} elseif ($Mode -eq "http500") {
    $url = "$baseUrl?force_http_error=true"
} elseif ($Mode -eq "business_fail") {
    $url = "$baseUrl?simulate_fail=true"
} else {
    Write-Host "Unknown mode: $Mode"
    Write-Host "Allowed modes: normal, slow, http500, business_fail"
    exit 1
}

$end = (Get-Date).AddSeconds($Seconds)

while ((Get-Date) -lt $end) {
    try {
        Invoke-WebRequest -Uri $url -UseBasicParsing | Out-Null
        Write-Host "request sent: $Mode"
    } catch {
        Write-Host "request failed or expected error: $Mode"
    }

    Start-Sleep -Milliseconds $SleepMs
}
```

运行示例：

```powershell
.\demo_traffic.ps1 -Mode normal -Seconds 60
.\demo_traffic.ps1 -Mode slow -Seconds 120
.\demo_traffic.ps1 -Mode http500 -Seconds 120
.\demo_traffic.ps1 -Mode business_fail -Seconds 120
```

第 42 天真正要交付的不是更多业务代码，而是一份能把前面 6 天工程讲清楚的 Demo 文档。这个 README 写好后，第六周监控链路就有了比较完整的面试展示材料。
