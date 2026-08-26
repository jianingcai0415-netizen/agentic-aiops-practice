---
incident_id: INC-002
title: service_a 被下游 service_b 拖慢
services: [service_a, service_b]
tags: [downstream, timeout, dependency, latency]
severity: P1
---

# service_a 被下游 service_b 拖慢

## Symptoms

- 告警服务是 `service_a`。
- `service_a` 日志出现 `Downstream service_b timeout while checking inventory.`。
- `service_a` CPU 和内存正常。
- `service_b` P95 延迟明显升高。

## Root Cause

`service_a` 本身无明显资源瓶颈，真正慢点来自同步调用下游 `service_b`。由于调用链缺少熔断，`service_a` 线程池被等待请求占满。

## Mitigation

1. 给 `service_a -> service_b` 调用增加 timeout 和 fallback。
2. 对 `service_b` 接口增加熔断和限流。
3. 在 Trace 中标记下游等待耗时。
4. 优先排查 `service_b` 指标和日志。

## RAG Value

用于提醒 Agent：入口告警服务不一定是根因服务，必须结合拓扑和下游指标分析。
