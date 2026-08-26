# Day 39: PromQL 查询语法与 AIOps 指标分析笔记

## 0. PromQL 写在哪里

PromQL 不是写到 PowerShell 终端里，也不是写到 Python 文件里。

PromQL 应该输入到 Prometheus Web UI 的查询框中：

```text
http://127.0.0.1:9090
```

常见动作位置：

| 动作 | 位置 |
| --- | --- |
| 启动 FastAPI | PowerShell 终端 |
| 启动 Prometheus | PowerShell 终端 |
| 制造请求流量 | PowerShell 终端或浏览器 |
| 输入 PromQL 查询 | Prometheus 浏览器页面 |
| 保存 PromQL 笔记 | `promql_notes.md` |

## 1. 本日依赖的指标

第 37 天 FastAPI 服务中已经埋点了这些指标：

```text
aiops_http_requests_total
aiops_http_errors_total
aiops_business_failures_total
aiops_http_in_progress_requests
aiops_http_request_duration_seconds_bucket
aiops_http_request_duration_seconds_sum
aiops_http_request_duration_seconds_count
```

它们的含义：

| 指标 | 类型 | 含义 |
| --- | --- | --- |
| `aiops_http_requests_total` | Counter | HTTP 请求总数 |
| `aiops_http_errors_total` | Counter | HTTP 5xx 或未处理异常总数 |
| `aiops_business_failures_total` | Counter | HTTP 200 但业务失败的次数 |
| `aiops_http_in_progress_requests` | Gauge | 当前正在处理的请求数 |
| `aiops_http_request_duration_seconds_bucket` | Histogram bucket | 请求耗时分桶 |
| `aiops_http_request_duration_seconds_sum` | Histogram sum | 请求总耗时 |
| `aiops_http_request_duration_seconds_count` | Histogram count | 请求总次数 |

## 2. PromQL 基础语法

### 2.1 直接查询一个指标

```promql
aiops_http_requests_total
```

作用：查看所有带不同 label 的请求计数序列。

Prometheus 会返回类似：

```text
aiops_http_requests_total{endpoint="/api/order",http_status="200",method="GET",service="service_a"} 10
aiops_http_requests_total{endpoint="/api/order",http_status="500",method="GET",service="service_a"} 2
```

### 2.2 使用 label 过滤

```promql
aiops_http_requests_total{service="service_a"}
```

只查询 `service="service_a"` 的请求。

查询某个接口：

```promql
aiops_http_requests_total{endpoint="/api/order"}
```

查询 HTTP 500：

```promql
aiops_http_requests_total{http_status="500"}
```

### 2.3 精确匹配和正则匹配

精确匹配：

```promql
http_status="500"
```

正则匹配：

```promql
http_status=~"5.."
```

`5..` 表示所有 5xx 状态码，例如：

```text
500
502
503
504
```

排除匹配：

```promql
http_status!="200"
```

正则排除：

```promql
endpoint!~"/metrics|/health"
```

## 3. Counter 为什么要配合 rate

Counter 只增不减，例如：

```promql
aiops_http_requests_total
```

这个值本身只表示“服务启动后累计发生过多少次请求”。它不能直接告诉你当前系统忙不忙。

要看当前流量压力，需要使用：

```promql
rate(aiops_http_requests_total[5m])
```

含义：

```text
过去 5 分钟内，每秒平均增长多少。
```

这就把累计请求数转换成 QPS。

类比：

```text
Counter 原始值：汽车总里程
rate(Counter)：汽车速度
```

在 AIOps 中，Agent 更关心速度突变，而不是总量本身。

## 4. range vector 时间窗口

PromQL 中：

```promql
[5m]
```

表示过去 5 分钟的时间窗口。

常见窗口：

| 写法 | 含义 |
| --- | --- |
| `[1m]` | 过去 1 分钟 |
| `[5m]` | 过去 5 分钟 |
| `[15m]` | 过去 15 分钟 |
| `[1h]` | 过去 1 小时 |

窗口越短，越灵敏，但更容易抖动。

窗口越长，越平滑，但可能掩盖短暂异常。

本地学习建议先用：

```promql
[5m]
```

如果你刚刚制造完流量，查询结果为空，可以临时改成：

```promql
[1m]
```

但前提是 Prometheus 已经完成至少两次 scrape。

## 5. sum 的聚合用法

直接查：

```promql
rate(aiops_http_requests_total{service="service_a"}[5m])
```

可能会返回很多条序列，因为 label 不同：

```text
endpoint
http_status
method
instance
job
```

如果想看整体 QPS：

```promql
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

如果想保留接口维度：

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

如果想保留接口和状态码维度：

```promql
sum by (endpoint, http_status) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

可以这样记：

```text
sum(...)：全部聚合成一条线
sum by (endpoint)(...)：聚合时保留 endpoint 维度
sum by (endpoint, http_status)(...)：保留 endpoint 和 http_status 维度
```

## 6. 查询整体 QPS

```promql
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

含义：

```text
service_a 在过去 5 分钟内的平均每秒请求数。
```

这个查询适合回答：

```text
现在系统整体流量大不大？
流量有没有突然跌到 0？
压测脚本有没有真的打进来？
```

## 7. 按接口查询 QPS

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

含义：

```text
分别查看 /api/order、/metrics、/health 等接口的 QPS。
```

AIOps 价值：

```text
整体流量异常时，Agent 需要继续判断到底是哪个接口变化。
```

## 8. 按接口和状态码查询 QPS

```promql
sum by (endpoint, http_status) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

含义：

```text
分别查看每个接口、每种 HTTP 状态码的请求速率。
```

例如：

```text
/api/order 200 QPS
/api/order 500 QPS
/metrics 200 QPS
```

这个查询适合定位错误集中在哪个接口。

## 9. 查询 HTTP 5xx 错误 QPS

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m]))
```

含义：

```text
过去 5 分钟内，service_a 每秒发生多少次 HTTP 5xx。
```

注意：

```text
HTTP 5xx 是协议层错误。
HTTP 200 但 order_status=failed 不属于这里。
```

## 10. 查询整体 HTTP 错误率

```promql
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

含义：

```text
HTTP 5xx QPS / HTTP 总 QPS
```

结果是 0 到 1 之间的小数。

如果想显示百分比：

```promql
100 *
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

如果结果是：

```text
25
```

表示：

```text
HTTP 错误率约为 25%
```

## 11. 按接口查询 HTTP 错误率

```promql
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m])
)
/
sum by (endpoint) (
  rate(aiops_http_requests_total{service="service_a"}[5m])
)
```

含义：

```text
分别计算每个接口的 HTTP 5xx 错误率。
```

这个查询非常适合后续告警：

```text
/api/order 错误率升高
/metrics 正常
/health 正常
```

这说明业务接口有问题，而不是整个服务完全不可用。

## 12. 查询业务失败率

第 37 天额外埋了业务失败指标：

```promql
aiops_business_failures_total
```

这是为了区分：

```text
HTTP 500：协议层失败
HTTP 200 + order_status=failed：业务层失败
```

查询 `/api/order` 业务失败率：

```promql
sum(rate(aiops_business_failures_total{service="service_a", endpoint="/api/order"}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a", endpoint="/api/order"}[5m]))
```

百分比版本：

```promql
100 *
sum(rate(aiops_business_failures_total{service="service_a", endpoint="/api/order"}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a", endpoint="/api/order"}[5m]))
```

这能解释之前压测时出现的现象：

```text
http=200，但是业务未成功。
```

HTTP 成功只代表请求被服务正常处理，不代表订单业务一定成功。

## 13. 查询平均延迟

Histogram 会自动生成：

```text
aiops_http_request_duration_seconds_sum
aiops_http_request_duration_seconds_count
```

平均延迟公式：

```promql
sum(rate(aiops_http_request_duration_seconds_sum{service="service_a", endpoint="/api/order"}[5m]))
/
sum(rate(aiops_http_request_duration_seconds_count{service="service_a", endpoint="/api/order"}[5m]))
```

含义：

```text
/api/order 过去 5 分钟的平均响应时间。
```

单位是秒。

但平均值只能辅助观察，不能作为唯一判断标准。

## 14. 查询 P95 延迟

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[5m])
  )
)
```

含义：

```text
/api/order 过去 5 分钟的 P95 响应时间。
```

P95 表示：

```text
95% 的请求耗时都低于这个值。
```

注意：计算 Histogram 分位数时，必须保留 `le` 标签。

正确：

```promql
sum by (le) (...)
```

错误：

```promql
sum(...)
```

因为 `le` 是 bucket 边界，没有它就无法计算分位数。

## 15. 按接口查询 P95 延迟

```promql
histogram_quantile(
  0.95,
  sum by (le, endpoint) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a"}[5m])
  )
)
```

含义：

```text
分别计算每个 endpoint 的 P95 延迟。
```

这适合做 Grafana 面板：

```text
/api/order P95
/health P95
/metrics P95
```

## 16. 查询 P99 延迟

```promql
histogram_quantile(
  0.99,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[5m])
  )
)
```

含义：

```text
/api/order 过去 5 分钟的 P99 响应时间。
```

P99 比 P95 更关注极端尾部请求，但也更容易抖动。

## 17. 查询当前正在处理的请求数

```promql
aiops_http_in_progress_requests{service="service_a"}
```

这是 Gauge。

含义：

```text
当前每个接口正在处理中的请求数量。
```

如果某个接口发生阻塞，可能会看到：

```text
in_progress 持续升高
P95 延迟升高
QPS 下降
```

这在 AIOps 中通常意味着服务被下游依赖、锁、线程池或慢查询拖住。

## 18. 查询 5 分钟请求增量

```promql
increase(aiops_http_requests_total{service="service_a"}[5m])
```

含义：

```text
过去 5 分钟内新增了多少请求。
```

`increase()` 比 `rate()` 更适合手动验证，因为它返回的是增量总数，而不是每秒速率。

例如：

```text
increase = 20
```

表示：

```text
过去 5 分钟新增了 20 次请求。
```

## 19. 查询 Prometheus 是否抓取成功

```promql
up{job="fastapi_service_a"}
```

含义：

```text
1 表示 Prometheus 成功抓取 FastAPI /metrics。
0 表示抓取失败。
```

如果 `up` 是 0，优先排查：

```text
FastAPI 是否运行在 8000 端口
FastAPI 是否使用 --host 0.0.0.0 启动
prometheus.yml 是否使用 host.docker.internal:8000
Docker Desktop 是否正常运行
```

## 20. 查询 Prometheus 抓取耗时

```promql
scrape_duration_seconds{job="fastapi_service_a"}
```

含义：

```text
Prometheus 抓取 /metrics 花了多少秒。
```

如果这个值升高，说明 `/metrics` 自身可能变慢。

## 21. 查询 Prometheus 抓取样本数

```promql
scrape_samples_scraped{job="fastapi_service_a"}
```

含义：

```text
Prometheus 每次从 FastAPI /metrics 抓到了多少条样本。
```

如果你新增了更多指标，这个值会变大。

## 22. 为什么延迟一般看 P95，而不是平均值

平均值会掩盖长尾慢请求。

例子：

```text
99 个请求耗时 10ms
1 个请求耗时 5000ms
```

平均值：

```text
(99 * 10 + 5000) / 100 = 59.9ms
```

看起来系统很健康。

但对那个等待 5 秒的用户来说，体验已经很差。

P95 / P99 关注的是尾部请求：

```text
P95：95% 的请求都低于这个耗时。
P99：99% 的请求都低于这个耗时。
```

在微服务系统里，慢请求、下游依赖阻塞、数据库慢查询、线程池耗尽，通常会先体现在 P95/P99 上。

所以 AIOps Agent 诊断延迟问题时，应优先看：

```text
P95 / P99 延迟
错误率
QPS
in_progress
```

平均延迟只能作为辅助。

## 23. 第 39 天验收查询

至少要能在 Prometheus 页面查出以下三类核心指标。

### QPS

```promql
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

### HTTP 错误率

```promql
100 *
sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[5m]))
/
sum(rate(aiops_http_requests_total{service="service_a"}[5m]))
```

### P95 延迟

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[5m])
  )
)
```

如果这三类都有结果，第 39 天达标。

## 24. 常见问题

### 查询结果为空

可能原因：

```text
Prometheus target 不是 UP
FastAPI 服务没启动
刚制造完流量，还没等到下一次 scrape
过去 5 分钟没有对应请求
label 写错了，比如 endpoint 或 service 不匹配
```

先查：

```promql
up{job="fastapi_service_a"}
```

再查：

```promql
aiops_http_requests_total
```

确认原始指标存在后，再写复杂查询。

### QPS 很小

本地手动请求很少，所以 QPS 可能是：

```text
0.01
0.03
0.1
```

这是正常的。QPS 表示每秒请求数，不是请求总数。

### 刚访问接口，Prometheus 没变化

Prometheus 是 Pull 模型，按 `scrape_interval` 定期抓取。

如果配置是：

```yaml
scrape_interval: 15s
```

那就至少等 15 秒。

### P95 结果看起来不准

Histogram 的 P95 是根据 bucket 估算出来的，不是逐条请求精确排序。

本地请求量太少时，P95 会比较跳。

生产环境请求量越大，P95 越稳定。

## 25. 面试表达

可以这样讲：

```text
我在第 39 天使用 PromQL 对第 37 天埋点得到的 Counter 和 Histogram 指标进行查询。对于请求总数这类 Counter，我不会直接看累计值，而是用 rate() 将它转换成每秒请求速率，也就是 QPS。对于多实例或多标签场景，我使用 sum() 做聚合，并通过 sum by(endpoint) 保留关键接口维度。

错误率不是一个原生指标，而是通过 5xx 请求 QPS 除以总请求 QPS 得到的衍生指标。延迟方面，我没有只看平均值，因为平均值容易掩盖长尾慢请求，而是基于 Histogram bucket 使用 histogram_quantile(0.95, ...) 计算 P95 延迟。

这个查询链路能够支撑 AIOps Agent 从指标层识别三类核心异常：QPS 突变、错误率升高和长尾延迟恶化。后续 Agent 可以再结合日志和 trace_id 去定位根因服务。
```
