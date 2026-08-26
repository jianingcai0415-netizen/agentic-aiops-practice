---
incident_id: INC-105
title: 缓存击穿导致 MySQL 连接数打满
services: [service_b, redis_inventory_cache, mysql_inventory]
severity: P1
tags: [cache, redis, mysql, connection_pool, traffic_spike]
---

# 缓存击穿导致 MySQL 连接数打满

## Symptoms

- `service_b` 查询库存接口延迟升高。
- Redis 命中率骤降。
- MySQL 连接数接近上限。
- 上游订单接口出现级联超时。

## Metrics

- `redis_cache_hit_ratio` 从 0.96 降到 0.21。
- `mysql_active_connections = 498`
- `mysql_max_connections = 500`
- `service_b_p95_latency_seconds = 4.2`
- `service_a_downstream_timeout_rate = 0.31`

## Logs

- `Redis cache miss burst detected for hot key inventory:item:1001`
- `SQLTransientConnectionException: Connection is not available`
- `Downstream inventory query timeout`

## Root Cause

热点库存 key 同时过期，短时间大量请求绕过 Redis 直接访问 MySQL。MySQL 连接池被打满，导致 `service_b` 延迟升高并拖慢上游服务。

## Mitigation

1. 给热点 key TTL 增加随机抖动。
2. 对热点 key 做缓存预热。
3. 增加 Redis 命中率和 MySQL 连接池告警。
4. 对库存查询增加请求合并和限流保护。
