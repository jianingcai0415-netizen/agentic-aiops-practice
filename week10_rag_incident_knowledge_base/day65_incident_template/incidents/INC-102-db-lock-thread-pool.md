---
incident_id: INC-102
title: 数据库锁表拖垮上游 HTTP 线程池
services: [service_a, service_b, mysql_inventory]
severity: P0
tags: [database, lock, thread_pool, cascading_failure, timeout]
---

# 数据库锁表拖垮上游 HTTP 线程池

## Symptoms

- `service_a` 大量请求返回 500 或超时。
- `service_b` 库存检查接口响应时间急剧升高。
- 上游看起来像 `service_a` 故障，但根因在下游数据库。

## Metrics

- `service_a_p95_latency_seconds = 5.6`
- `service_a_error_rate = 0.42`
- `service_b_p95_latency_seconds = 5.1`
- `mysql_lock_wait_seconds_max = 60`
- `tomcat_threads_busy_ratio = 0.98`

## Logs

- `java.sql.SQLTransactionRollbackException: Lock wait timeout exceeded`
- `HTTP thread pool exhausted while waiting for service_b`
- `Downstream timeout: inventory check exceeded 3000ms`

## Root Cause

库存表发生长事务锁表，`service_b` 查询库存时持续等待数据库锁。`service_a` 同步等待 `service_b`，最终 HTTP 线程池耗尽，形成级联故障。

## Mitigation

1. Kill 阻塞库存表的长事务。
2. 给库存更新 SQL 增加索引并缩短事务范围。
3. 给 `service_a -> service_b` 调用增加熔断和 fallback。
4. 增加数据库锁等待时间告警。
