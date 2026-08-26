---
incident_id: INC-005
title: payment_service 数据库连接池耗尽
services: [payment_service, payment_db]
tags: [database, connection_pool, payment, latency]
severity: P0
---

# payment_service 数据库连接池耗尽

## Symptoms

- `payment_service` 错误率升高。
- 日志出现 `Connection pool exhausted`。
- 支付接口 P95 延迟超过 5s。
- 上游 `service_a` 订单流程失败。

## Root Cause

支付服务发布后新增事务逻辑，但异常路径没有释放数据库连接，导致连接池逐渐耗尽。

## Mitigation

1. 回滚支付服务。
2. 修复异常路径连接释放逻辑。
3. 增加连接池使用率 Gauge 指标。
4. 增加数据库连接泄漏单元测试。

## RAG Value

用于匹配“支付失败”“连接池耗尽”“上游订单失败”类故障。
