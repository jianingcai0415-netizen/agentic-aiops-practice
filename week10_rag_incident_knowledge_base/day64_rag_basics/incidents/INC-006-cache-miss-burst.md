---
incident_id: INC-006
title: Redis 缓存雪崩导致下游数据库压力升高
services: [service_b, redis_inventory_cache, mysql_inventory]
tags: [redis, cache, database, qps, latency]
severity: P1
---

# Redis 缓存雪崩导致下游数据库压力升高

## Symptoms

- `service_b` QPS 没有明显异常，但 P95 延迟升高。
- Redis 命中率骤降。
- `mysql_inventory` 查询量升高。
- 日志出现 `Redis cache miss burst detected.`。

## Root Cause

缓存 key 同时过期，导致大量请求绕过 Redis 直接打到 MySQL，引发数据库压力升高和查询延迟。

## Mitigation

1. 给缓存 TTL 增加随机抖动。
2. 对热点 key 增加预热机制。
3. 增加 Redis 命中率告警。
4. 对数据库增加限流保护。

## RAG Value

适合匹配“缓存 miss”“数据库压力升高”“延迟升高但 QPS 正常”类故障。
