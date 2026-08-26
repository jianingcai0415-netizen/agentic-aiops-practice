---
incident_id: INC-003
title: Kubernetes CPU Limit 配置过低导致限流
services: [service_a]
tags: [cpu, kubernetes, throttling, config_change]
severity: P2
---

# Kubernetes CPU Limit 配置过低导致限流

## Symptoms

- `service_a` CPU 使用率长期接近 100%。
- QPS 没有明显升高。
- P95 延迟缓慢升高。
- 日志中没有大量 ERROR。

## Root Cause

发布配置时将 `service_a` 的 CPU limit 从 `1000m` 降到 `300m`，导致容器发生 CPU throttling。业务代码没有明显 Bug，但容器被运行时限制。

## Mitigation

1. 恢复 CPU limit 到 `1000m`。
2. 检查 HPA 扩容策略。
3. 增加 `container_cpu_cfs_throttled_seconds_total` 告警。
4. 将资源配置变更纳入发布审计。

## RAG Value

当 CPU 高但 ERROR 日志少时，本案例可提醒 Agent 优先检查资源限制和配置变更。
