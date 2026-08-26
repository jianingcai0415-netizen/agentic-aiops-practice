---
incident_id: INC-101
title: Java 内存泄漏导致 Full GC 与 OOM
services: [order_service]
severity: P1
tags: [memory, java, full_gc, oom, slow_burn]
---

# Java 内存泄漏导致 Full GC 与 OOM

## Symptoms

- `order_service` 响应逐渐变慢，接口偶发超时。
- Pod 在高峰期多次重启。
- 用户侧表现为订单提交卡顿和少量失败。

## Metrics

- `jvm_memory_used_bytes` 持续上升。
- `jvm_gc_pause_seconds_count` 在 30 分钟内快速增加。
- `http_request_duration_seconds_p95` 从 0.3s 升高到 4.8s。
- `container_restart_count` 在 1 小时内增加 3 次。

## Logs

- `java.lang.OutOfMemoryError: Java heap space`
- `Full GC pause exceeded threshold: 5.2s`
- `Killed process due to memory limit`

## Root Cause

新版本在订单聚合逻辑中引入本地缓存，但没有设置最大容量和 TTL。缓存对象持续堆积，引发频繁 Full GC，最终触发 OOM Kill。

## Mitigation

1. 立即回滚 `order_service` 到上一稳定版本。
2. 给本地缓存增加最大容量和过期时间。
3. 增加 JVM heap 使用率与 Full GC 次数告警。
4. 在压测中加入长时间运行场景，观察内存趋势。
