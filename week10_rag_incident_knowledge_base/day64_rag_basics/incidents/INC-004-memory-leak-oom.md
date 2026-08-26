---
incident_id: INC-004
title: service_c 内存泄漏导致 OOM
services: [service_c]
tags: [memory, oom, slow_burn, deployment]
severity: P1
---

# service_c 内存泄漏导致 OOM

## Symptoms

- `service_c` memory_usage_percent 持续上升。
- 错误不是瞬间爆发，而是发布数小时后逐渐出现。
- Pod 多次重启。
- 日志出现 `OutOfMemoryError`。

## Root Cause

`service_c` 新版本引入本地缓存，但没有设置最大容量和过期策略，导致内存持续增长，最终 OOM。

## Mitigation

1. 回滚到上一版本。
2. 给本地缓存设置最大容量和 TTL。
3. 增加内存趋势告警。
4. 对慢性故障查询 24 小时发布记录。

## RAG Value

适合匹配“内存持续上涨”“发布后数小时才爆发”“OOM”类告警。
