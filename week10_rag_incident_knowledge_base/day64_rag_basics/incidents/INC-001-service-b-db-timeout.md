---
incident_id: INC-001
title: service_b 发布后库存数据库超时
services: [service_a, service_b, mysql_inventory]
tags: [database, timeout, deployment, cascading_failure]
severity: P1
---

# service_b 发布后库存数据库超时

## Symptoms

- `service_a` P95 延迟从 0.2s 升高到 3.4s。
- `service_a` 错误率升高到 35%。
- `service_b` 日志出现 `inventory_db_timeout`。
- 典型日志：`Inventory database timeout while executing SELECT stock FROM inventory.`

## Root Cause

`service_b` 发布 `v2.0.0` 后修改了库存查询逻辑，新 SQL 缺少索引，导致 `mysql_inventory` 慢查询和连接等待。

## Mitigation

1. 回滚 `service_b` 到 `v1.9.3`。
2. 给库存表查询字段补充索引。
3. 增加数据库慢查询告警。
4. 发布前补充压测用例。

## RAG Value

当当前告警出现 `service_a high latency`、`service_b timeout`、`database timeout` 时，本案例应被优先召回。
