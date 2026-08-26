# 第 26 天：异常检测算法效果对比

## 总体指标对比

| algorithm | total | true_anomalies | alarm_count | TP | FP | FN | TN | accuracy | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| global_zscore | 10080 | 163 | 133 | 133 | 0 | 30 | 9917 | 0.997 | 1.0 | 0.816 | 0.8986 |
| rolling_zscore | 10080 | 163 | 44 | 14 | 30 | 149 | 9887 | 0.9822 | 0.3182 | 0.0859 | 0.1353 |
| isolation_forest | 10080 | 163 | 202 | 94 | 108 | 69 | 9809 | 0.9824 | 0.4653 | 0.5767 | 0.5151 |
| dummy_all_normal | 10080 | 163 | 0 | 0 | 0 | 163 | 9917 | 0.9838 | 0.0 | 0.0 | 0.0 |

## 按异常类型的召回率

| algorithm | anomaly_type | total | detected | recall_by_type |
| --- | --- | --- | --- | --- |
| global_zscore | contextual_qps_drop_error_spike | 16 | 16 | 1.0 |
| global_zscore | downstream_latency_level_shift | 21 | 21 | 1.0 |
| global_zscore | memory_leak_level_shift | 121 | 91 | 0.7521 |
| global_zscore | spike_cpu_latency | 1 | 1 | 1.0 |
| global_zscore | traffic_spike_cc_attack | 4 | 4 | 1.0 |
| rolling_zscore | contextual_qps_drop_error_spike | 16 | 5 | 0.3125 |
| rolling_zscore | downstream_latency_level_shift | 21 | 3 | 0.1429 |
| rolling_zscore | memory_leak_level_shift | 121 | 1 | 0.0083 |
| rolling_zscore | spike_cpu_latency | 1 | 1 | 1.0 |
| rolling_zscore | traffic_spike_cc_attack | 4 | 4 | 1.0 |
| isolation_forest | contextual_qps_drop_error_spike | 16 | 16 | 1.0 |
| isolation_forest | downstream_latency_level_shift | 21 | 21 | 1.0 |
| isolation_forest | memory_leak_level_shift | 121 | 52 | 0.4298 |
| isolation_forest | spike_cpu_latency | 1 | 1 | 1.0 |
| isolation_forest | traffic_spike_cc_attack | 4 | 4 | 1.0 |

## 结论摘要

- Accuracy 在 AIOps 异常检测中不可靠，因为正常样本远多于异常样本。
- Precision 反映误报控制能力。
- Recall 反映漏报控制能力。
- F1 综合平衡 Precision 和 Recall。
- 全局 Z-score 简单透明，但容易被周期性和趋势误导。
- Rolling Z-score 使用动态基线，更适合单指标时间序列异常。
- Isolation Forest 能处理多指标组合异常，但解释性弱于 Z-score。
