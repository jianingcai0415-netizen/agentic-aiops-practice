---
incident_id: INC-103
title: 第三方支付证书过期导致 SSL 握手失败
services: [payment_service, external_payment_gateway]
severity: P0
tags: [payment, ssl, certificate, third_party, dependency]
---

# 第三方支付证书过期导致 SSL 握手失败

## Symptoms

- 支付成功率明显下降。
- 下单流程中支付步骤失败，但订单创建服务本身正常。
- 故障集中在调用外部支付网关的请求。

## Metrics

- `payment_success_rate` 从 0.997 降到 0.61。
- `payment_service_error_rate = 0.39`
- `external_gateway_call_latency_p95 = 2.4`
- `service_a_qps` 基本稳定。

## Logs

- `javax.net.ssl.SSLHandshakeException: PKIX path validation failed`
- `certificate has expired`
- `Failed to call external payment gateway`

## Root Cause

外部支付网关证书过期，`payment_service` 与网关建立 TLS 连接时 SSL 握手失败，导致支付请求大量失败。

## Mitigation

1. 联系第三方支付网关确认并更新证书。
2. 临时切换备用支付通道。
3. 给证书有效期增加提前 14 天告警。
4. 支付依赖调用增加降级策略和清晰错误码。
