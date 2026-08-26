# Day 40: Grafana 仪表盘复盘

第 40 天的目标是把第 39 天整理好的 PromQL 查询，配置成 Grafana Dashboard，让 Prometheus 中的时序指标变成人类可以快速观察的图表。

本日重点不是新增 FastAPI 代码，而是理解这条展示链路：

```text
FastAPI /metrics -> Prometheus 抓取和存储 -> Grafana Data Source 查询 -> Dashboard Panel 展示
```

## 本日验收目标

来自原计划：

- 知识：Dashboard、Panel、Data Source。
- 任务：接入 Prometheus，创建服务仪表盘。
- 编码：配置 QPS、错误率、延迟、请求数图表。
- 验收：Grafana 能看到实时曲线。
- 复盘：说明 Dashboard 在排障中的作用。

## 当前目录

```text
day40_grafana/
├── README.md
├── docker-compose.yml
├── prometheus.yml
└── grafana/
    └── provisioning/
        └── datasources/
            └── prometheus.yml
```

其中：

- `docker-compose.yml`：启动 Prometheus 和 Grafana。
- `prometheus.yml`：配置 Prometheus 抓取 FastAPI `/metrics`。
- `grafana/provisioning/datasources/prometheus.yml`：配置 Grafana 自动接入 Prometheus。

## 操作位置区分

| 操作 | 位置 |
| --- | --- |
| 启动 FastAPI | PowerShell 终端 |
| 启动 Prometheus / Grafana | PowerShell 终端 |
| 访问 Prometheus targets | 浏览器 |
| 登录 Grafana | 浏览器 |
| 创建 Dashboard / Panel | 浏览器 Grafana 页面 |
| 输入 PromQL | Grafana Panel 的 query 输入框 |

## 启动 FastAPI

在第一个终端执行：

```powershell
cd C:\path\to\aiops-practice

.\.venv\Scripts\python.exe -m uvicorn week06_prometheus_grafana_alert.day37_service_a_metrics:app --host 0.0.0.0 --port 8000
```

验证 FastAPI 指标：

```text
http://127.0.0.1:8000/metrics
```

能看到 `aiops_http_requests_total` 就说明应用指标正常暴露。

## 启动 Prometheus 和 Grafana

在第二个终端执行：

```powershell
cd C:\path\to\aiops-practice\week06_prometheus_grafana_alert\day40_grafana

docker compose up -d
```

Prometheus 页面：

```text
http://127.0.0.1:9090
```

Prometheus 抓取状态：

```text
http://127.0.0.1:9090/targets
```

需要看到：

```text
fastapi_service_a    UP
```

Grafana 页面：

```text
http://127.0.0.1:3000
```

默认登录：

```text
username: admin
password: admin
```

## Data Source 理解

Grafana 本身不存储时序数据，它只是展示层。

在本 Demo 中：

```text
Prometheus：负责抓取、存储、查询指标。
Grafana：负责把 PromQL 查询结果画成图表。
```

Grafana 连接 Prometheus 时，在 Docker Compose 网络里应使用：

```text
http://prometheus:9090
```

不要在 Grafana 容器内部写：

```text
http://127.0.0.1:9090
```

因为 Grafana 容器里的 `127.0.0.1` 指向 Grafana 自己，而不是 Prometheus。

## 推荐 Dashboard 面板

### Panel 1: QPS by Endpoint

类型：

```text
Time series
```

PromQL：

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

作用：

```text
观察 /api/order、/health、/metrics 等接口的请求速率。
```

### Panel 2: HTTP 5xx Error Rate

类型：

```text
Stat
```

PromQL：

```promql
100 *
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

作用：

```text
观察协议层错误率。
```

建议阈值：

```text
0-1%：绿色
1-5%：黄色
5% 以上：红色
```

### Panel 3: Business Failure Rate

类型：

```text
Stat
```

PromQL：

```promql
100 *
sum(rate(aiops_business_failures_total{service="service_a", endpoint="/api/order"}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a", endpoint="/api/order"}[5m]))
```

作用：

```text
观察 HTTP 200 但 order_status=failed 的业务失败。
```

### Panel 4: P95 Latency by Endpoint

类型：

```text
Time series
```

PromQL：

```promql
histogram_quantile(
  0.95,
  sum by (le, endpoint) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a"}[5m])
  )
)
```

作用：

```text
观察长尾慢请求。
```

### Panel 5: Total Requests

类型：

```text
Stat
```

PromQL：

```promql
sum(aiops_http_requests_total{service="service_a"})
```

作用：

```text
展示服务启动以来累计请求数。
```

注意：它是累计值，不代表当前流量压力。当前流量压力要看 QPS。

### Panel 6: In Progress Requests

类型：

```text
Gauge
```

PromQL：

```promql
sum by (endpoint) (
  aiops_http_in_progress_requests{service="service_a"}
)
```

作用：

```text
观察当前正在处理的请求数。
```

如果某个接口被慢请求卡住，这个值可能持续升高。

## 制造流量观察图表

在第三个终端执行。

正常请求：

```powershell
1..30 | ForEach-Object {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order" -UseBasicParsing | Out-Null
}
```

慢请求：

```powershell
1..10 | ForEach-Object {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_slow=true" -UseBasicParsing | Out-Null
}
```

业务失败：

```powershell
1..5 | ForEach-Object {
    Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?simulate_fail=true" -UseBasicParsing | Out-Null
}
```

HTTP 500：

```powershell
1..5 | ForEach-Object {
    try {
        Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/order?force_http_error=true" -UseBasicParsing | Out-Null
    } catch {
        Write-Host "expected 500"
    }
}
```

制造流量后等待 15 到 30 秒，因为 Prometheus 的 `scrape_interval` 是 15 秒。

## 现象对应关系

| 操作 | Grafana 上应观察到的变化 | 含义 |
| --- | --- | --- |
| 普通访问 `/api/order` | QPS 上升，总请求数上升 | 正常流量进入系统 |
| `simulate_slow=true` | P95 延迟上升 | 存在长尾慢请求 |
| `simulate_fail=true` | 业务失败率上升，HTTP 错误率不一定上升 | HTTP 成功但业务失败 |
| `force_http_error=true` | HTTP 5xx 错误率上升 | 协议层故障 |

这四类现象对应 AIOps 排障中的四种核心信号：

```text
流量压力
长尾延迟
业务失败
协议错误
```

## Dashboard 在 RCA 中的作用

Dashboard 不是简单的大屏装饰，而是排障时的证据地图。

它的价值有三点：

1. 建立正常基线：只有知道正常的 QPS、错误率、P95 延迟长什么样，才能判断异常。
2. 发现时空关联：例如同一时间点 QPS 下跌、错误率升高、P95 飙升。
3. 支撑人机协同：未来 Agent 给出 RCA 结论后，工程师仍然可以用 Grafana 曲线验证证据。

## 面试表达

可以这样讲：

```text
我在第 40 天使用 Grafana 接入 Prometheus，并把第 39 天整理的 PromQL 查询配置成 Dashboard Panel。Grafana 本身不存储数据，它通过 Data Source 连接 Prometheus，在刷新 Dashboard 时向 Prometheus 查询时间序列，再将结果渲染成图表。

我设计了 QPS、HTTP 5xx 错误率、业务失败率、P95 延迟、总请求数和 in-progress 请求数这几个核心面板。这个 Dashboard 遵循从宏观到微观的排障逻辑：先看 QPS、错误率、P95 判断系统是否异常，再按 endpoint 下钻定位具体接口，最后结合业务失败率和 in-progress 请求判断是协议错误、业务失败，还是慢请求阻塞。

在 Agentic AIOps 场景中，Grafana 不是被 Agent 替代，而是作为人类和 Agent 对齐事实的可视化证据板。Agent 可以通过 PromQL 得出诊断结论，人类可以通过 Dashboard 验证曲线和时间关联。
```
