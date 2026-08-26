---
incident_id: INC-104
title: YAML 环境变量错误导致 CrashLoopBackOff
services: [inventory_service]
severity: P1
tags: [deployment, kubernetes, env, crashloop, config]
---

# YAML 环境变量错误导致 CrashLoopBackOff

## Symptoms

- `inventory_service` 发布后实例无法稳定启动。
- Kubernetes 显示 Pod 反复重启。
- 上游 `service_a` 调用库存接口失败。

## Metrics

- `kube_pod_container_status_restarts_total` 快速增加。
- `up{service="inventory_service"} = 0`
- `service_a_downstream_error_rate = 0.58`
- `inventory_service_qps = 0`

## Logs

- `KeyError: 'DATABASE_URL'`
- `Application startup failed: missing required environment variable DATABASE_URL`
- `Back-off restarting failed container`

## Root Cause

新版本 Kubernetes YAML 中将 `DATABASE_URL` 错写为 `DATABSE_URL`。应用启动时读取不到必要配置，导致容器启动失败并进入 CrashLoopBackOff。

## Mitigation

1. 修复 YAML 环境变量名称并重新部署。
2. 在 CI 中增加配置必填项校验。
3. 应用启动时输出结构化配置校验错误。
4. 给 CrashLoopBackOff 增加告警规则。
