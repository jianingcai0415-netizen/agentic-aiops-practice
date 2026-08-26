---
incident_id: INC-XXX
title: 组件 + 故障动作 + 业务结果
services: [service_name]
severity: P1
tags: [database, timeout, deployment]
---

# 组件 + 故障动作 + 业务结果

## Symptoms

- 用户或上游服务看到的现象。

## Metrics

- 触发告警的指标，例如 `p95_latency_seconds = 5.2`。

## Logs

- 代表性错误日志或堆栈指纹。

## Root Cause

说明真正根因，避免写成“系统恢复了”。

## Mitigation

1. 可执行的修复步骤。
2. 回滚、扩容、改配置、加索引等明确动作。
