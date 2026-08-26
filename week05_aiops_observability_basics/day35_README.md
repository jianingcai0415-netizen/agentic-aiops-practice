# Week 05: AIOps Observability Basics

本周完成了一个面向 Agentic AIOps 学习场景的微服务可观测性 Demo。项目用 FastAPI 搭建了两个服务：订单服务 Service A 和库存服务 Service B，并逐步加入服务调用、故障注入、结构化日志、trace_id 传递和并发压测脚本。

它的核心目的不是做一个复杂业务系统，而是亲手搭出一条最小可复现链路：

```text
用户请求 -> Service A -> Service B -> 故障注入 -> 日志观测 -> 压测复现 -> 根因复盘
```

这正好对应 AIOps 实习中常见的底层能力：理解微服务依赖、知道监控数据从哪里来、能主动制造故障样本，并能根据日志和调用链判断故障传播路径。

## 目录结构

```text
week05_aiops_observability_basics/
├── README.md
├── day29_aiops_concepts.md
├── day30_service_a.py
├── day31_service_a_and_b/
│   ├── day31_service_a.py
│   └── day31_service_b.py
├── day32_fault_injection/
│   ├── day_32_service_a.py
│   └── day_32_service_b.py
├── day33_structured_logging/
│   ├── day33_service_a.py
│   └── day33_service_b.py
└── day34_load_test/
    ├── day34_service_a.py
    ├── day34_service_b.py
    └── day34_load_test.py
```


## 系统架构

```mermaid
flowchart LR
    LT["day34_load_test.py<br/>并发压测脚本"] --> A["Service A<br/>Order Service<br/>/api/order<br/>port 8000"]
    U["Browser / User"] --> A
    A -->|"HTTP GET<br/>X-Trace-Id<br/>timeout=3s"| B["Service B<br/>Inventory Service<br/>/api/inventory<br/>port 8001"]
    B -->|"200 / 500 / delay"| A
    A --> LT
    A --> U

    B -.-> F["Fault Injection<br/>ERROR_RATE<br/>DELAY_RATE<br/>MAX_DELAY"]
    A -.-> LA["Structured Logs<br/>request_started<br/>downstream_call<br/>order_failed"]
    B -.-> LB["Structured Logs<br/>fault_injected<br/>inventory_checked<br/>request_finished"]
```

服务依赖关系：

```text
[Client] -> [Service A: Order] -> [Service B: Inventory]
```

Service A 是上游服务，Service B 是下游服务。一次用户下单请求会先到 Service A，然后由 Service A 内部调用 Service B 查询库存。只要 Service B 变慢或返回 500，Service A 的响应也会受到影响。

## 快速开始

以下命令都建议从本周根目录执行：

```powershell
cd C:\path\to\aiops-practice\week05_aiops_observability_basics
```

安装依赖：

```powershell
..\.venv\Scripts\python.exe -m pip install fastapi uvicorn requests
```

## 启动 Service B

Service B 是库存服务，负责提供 `/api/inventory`，并支持通过环境变量注入故障。

建议启动带结构化日志版本：

```powershell
$env:ERROR_RATE="0.3"
$env:DELAY_RATE="0.5"
$env:MAX_DELAY="3.0"

..\.venv\Scripts\python.exe -m uvicorn day33_structured_logging.day33_service_b:app --reload --port 8001
```

故障注入参数：

| 参数 | 含义 | 示例 |
| --- | --- | --- |
| `ERROR_RATE` | Service B 返回 HTTP 500 的概率 | `0.3` 表示 30% 概率失败 |
| `DELAY_RATE` | Service B 人为 sleep 的概率 | `0.5` 表示 50% 概率变慢 |
| `MAX_DELAY` | 最大 sleep 秒数 | `3.0` 表示最多延迟 3 秒 |

如果想先跑纯正常链路，可以改成：

```powershell
$env:ERROR_RATE="0"
$env:DELAY_RATE="0"
$env:MAX_DELAY="0"
```

## 启动 Service A

Service A 是订单服务，负责提供 `/api/order`，并在内部调用 Service B。

建议启动第 34 天版本：

```powershell
..\.venv\Scripts\python.exe -m uvicorn day34_load_test.day34_service_a:app --reload --port 8000
```

浏览器访问：

```text
http://127.0.0.1:8000/api/order
```

如果请求成功，会看到类似：

```json
{
  "service": "service_a",
  "api": "/api/order",
  "order_status": "success",
  "inventory_check": {
    "service": "service_b",
    "api": "/api/inventory",
    "status": "sufficient"
  },
  "trace_id": "..."
}
```

如果 Service B 注入了 500，Service A 会返回业务失败结果：

```json
{
  "service": "service_a",
  "api": "/api/order",
  "order_status": "failed",
  "reason": "Inventory service unavailable: ..."
}
```

这说明用户访问的是 A，但根因很可能在 B。

## 运行压测脚本

打开第三个终端：

```powershell
cd C:\path\to\aiops-practice\week05_aiops_observability_basics

..\.venv\Scripts\python.exe .\day34_load_test\day34_load_test.py
```

也可以调大并发和请求量：

```powershell
..\.venv\Scripts\python.exe .\day34_load_test\day34_load_test.py --concurrency 10 --requests 200 --timeout 6
```

压测脚本会统计：

- 总请求数。
- 成功数和失败数。
- 成功率和失败率。
- 平均响应时间。
- P50 / P95 延迟。
- QPS。
- HTTP 状态码分布。
- 失败原因分布。

这些指标就是后续接入 Prometheus 和 AIOps Agent 前的本地模拟版本。

## 关键接口

| 服务 | 端口 | 接口 | 作用 |
| --- | --- | --- | --- |
| Service A | `8000` | `/health` | 订单服务健康检查 |
| Service A | `8000` | `/api/order` | 创建订单，并调用库存服务 |
| Service B | `8001` | `/health` | 库存服务健康检查，并返回故障注入配置 |
| Service B | `8001` | `/api/inventory` | 返回库存信息，可能注入延迟或 500 |

## 日志观察方法

第 33 天开始，两个服务都使用 `logging` 输出结构化日志。重点观察字段：

| 字段 | 含义 |
| --- | --- |
| `service` | 日志来自 `service_a` 还是 `service_b` |
| `event` | 发生的事件，例如 `request_started`、`fault_injected` |
| `trace_id` | 一次完整调用链的 ID |
| `duration_ms` | 当前请求或下游调用耗时 |
| `status_code` | 当前服务返回的 HTTP 状态码 |
| `target_status_code` | Service A 调用 Service B 得到的状态码 |
| `fault_type` | 故障类型，例如 `http_500` 或 `latency` |

一次正常链路大概是：

```text
service_a request_started
service_a downstream_call_started
service_b request_started
service_b inventory_checked
service_b request_finished status_code=200
service_a downstream_call_finished target_status_code=200
service_a order_created
service_a request_finished status_code=200
```

一次 Service B 延迟故障大概是：

```text
service_b fault_injected fault_type=latency delay_seconds=...
service_b request_finished duration_ms 很高
service_a downstream_call_finished duration_ms 也变高
service_a request_finished duration_ms 也变高
```

结论：

```text
用户感受到 Service A 变慢，但根因是 Service B 变慢。
```

一次 Service B 500 故障大概是：

```text
service_b fault_injected fault_type=http_500
service_b request_finished status_code=500
service_a downstream_call_finished target_status_code=500
service_a downstream_request_error
service_a order_failed
```

结论：

```text
订单失败是表象，库存服务 500 是根因。
```

## 本周知识复盘

### Day 29: AIOps 基础概念

本日理解了可观测性的三大支柱：

- Metrics：连续数值指标，回答“系统是否异常”。
- Logs：离散文本事件，回答“具体发生了什么”。
- Traces：跨服务调用链，回答“问题发生在哪个环节”。

对应本项目：

- 压测统计结果模拟 Metrics。
- Service A 和 Service B 的 logging 模拟 Logs。
- `X-Trace-Id` 在 A 和 B 之间传递，模拟最小版 Trace。

### Day 30: FastAPI Service A

实现了订单服务的两个基础接口：

- `/health`：健康检查接口。
- `/api/order`：业务接口。

重点理解：

- FastAPI 路由如何绑定函数。
- JSON 响应如何返回给浏览器。
- 中间件如何统计请求耗时。

### Day 31: Service A 调用 Service B

新增库存服务 Service B，并让 Service A 内部调用 Service B：

```text
Service A /api/order -> Service B /api/inventory
```

重点理解：

- 微服务之间通过 HTTP 请求通信。
- 下游服务异常会影响上游服务。
- 服务拓扑对于根因定位非常重要。

### Day 32: 故障注入

Service B 支持通过环境变量制造两类故障：

- HTTP 500：显性错误。
- sleep 延迟：隐性慢调用。

重点理解：

- 主动制造故障是为了获得可复现的异常样本。
- 500 容易定位，延迟更容易引发级联失效。
- 环境变量能把配置和代码解耦。

### Day 33: 结构化日志

用 `logging` 替代 `print`，并在中间件里记录：

- 请求开始。
- 请求结束。
- HTTP 状态码。
- 耗时。
- 异常。
- trace_id。

重点理解：

- 日志不是给人临时看一眼，而是给系统长期检索和分析。
- `trace_id` 可以把 A 和 B 的日志串成一条调用链。
- Agent 做 RCA 时需要这些结构化上下文。

### Day 34: 并发压测

用 `ThreadPoolExecutor` 实现并发请求，持续打到 Service A。

重点理解：

- 没有流量就没有日志和曲线。
- 压测可以触发随机故障，让异常从系统里显形。
- P95 延迟比平均延迟更能体现尾部慢请求。

## 故障传播复盘

本项目最重要的诊断逻辑是：

```text
不要只看用户访问的入口服务，要沿着依赖链向下追。
```

例如：

```text
用户请求 /api/order 变慢
-> Service A 日志显示 downstream_call_finished duration_ms 很高
-> Service B 日志显示 fault_injected latency
-> 根因判断：Service B 延迟导致 Service A 变慢
```

再例如：

```text
用户请求 /api/order 返回 order_status=failed
-> Service A 日志显示 downstream_request_error
-> Service B 日志显示 status_code=500
-> 根因判断：Service B 注入 500，导致订单创建失败
```

这就是 AIOps 中的故障传播：

```text
下游故障 -> 上游受影响 -> 用户入口报警
```

## 面试 2 分钟讲稿

可以这样介绍本周 Demo：

```text
这一周我实现了一个最小版的 AIOps 可观测性微服务 Demo。系统由两个 FastAPI 服务组成：Service A 是订单服务，对外提供 /api/order；Service B 是库存服务，对内提供 /api/inventory。Service A 处理订单时会通过 HTTP 调用 Service B，因此形成了 A -> B 的服务依赖链。

为了模拟真实生产故障，我在 Service B 中加入了故障注入能力，可以通过环境变量控制随机 500 错误率和随机延迟概率。这样我可以稳定复现显性错误和隐性慢调用两类典型故障。

随后我为两个服务加入了结构化 logging 中间件，统一记录 request_started、request_finished、fault_injected、downstream_call 等事件，并通过 X-Trace-Id 在 A 和 B 之间传递调用链 ID。这样当用户看到订单服务变慢或失败时，我可以根据 trace_id 同时查看两个服务的日志，判断根因是在 Service A 自身，还是下游 Service B 的 500 或延迟导致。

最后我写了一个基于 ThreadPoolExecutor 的压测脚本，持续并发请求 Service A，统计成功率、失败率、QPS、平均延迟和 P95 延迟。这个脚本的作用是制造稳定流量，让故障注入真正暴露出来，也为后续接入 Prometheus、日志检索和大模型 Agent 根因分析打基础。
```

## 常见问题

### 为什么浏览器看到的是 Service A，但问题可能在 Service B？

因为用户访问的是入口服务 A。A 内部调用 B，如果 B 返回 500 或变慢，A 会把这个失败包装成订单失败或者整体变慢。所以入口报警不一定代表入口服务是根因。

### 为什么需要 trace_id？

没有 trace_id 时，A 和 B 的日志只是两堆散乱文本。有了同一个 trace_id，就能把一次用户请求在多个服务里的日志串起来，形成最小版调用链。

### 为什么压测脚本是必要的？

没有请求就不会触发中间件，不会产生新日志，也不会触发随机故障。压测脚本负责制造持续流量，让异常有机会出现。

### 为什么 P95 延迟重要？

平均延迟容易掩盖少数慢请求。P95 表示 95% 请求都能在这个耗时以内完成，更能体现用户体验中的尾部慢请求。

## 下一步扩展方向

下一周可以把本周 Demo 接入 Prometheus 和 Grafana：

- 用 Prometheus 拉取 Service A / Service B 的请求计数、错误率和延迟。
- 用 Grafana 画出 QPS、错误率、P95 延迟曲线。
- 设置告警规则，例如错误率超过阈值或 P95 延迟升高。
- 后续再把日志和指标交给 LLM Agent 做告警总结与根因分析。
