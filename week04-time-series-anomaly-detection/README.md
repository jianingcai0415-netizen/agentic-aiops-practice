# Week 04: 时序指标异常检测

## 本周目标

围绕 CPU、内存、QPS、延迟和错误率构建可重复的异常检测实验，对比全局 Z-score、Rolling Z-score 与 Isolation Forest，并使用人工注入标签进行 Precision、Recall 和 F1 评估。

## 数据流

```text
生成 7 天指标与 Ground Truth
-> 全局 Z-score
-> Rolling Z-score
-> Isolation Forest 多维检测
-> 多算法 Benchmark
-> detector.py 模块化封装
```

## 运行顺序

在本目录中运行：

```powershell
python .\day22_generate_anomaly_metrics.py
python .\day23_zscore_detection.py
python .\day24_rolling_zscore_detection.py
python .\day25_isolation_forest.py
python .\day26_compare_algorithms.py
python .\day27_metric_anomaly_detection\run_detector.py --algorithm iforest
```

项目总结见 [Day 28 文档](day28_README.md)，可复用算法接口见 [detector.py](day27_metric_anomaly_detection/detector.py)。

## 实习重点

- Accuracy 不适合极度类别不平衡的异常检测，必须结合 Precision、Recall、F1 和混淆矩阵。
- Rolling 窗口必须只使用历史数据，避免把当前异常泄漏进基线。
- Isolation Forest 的 `contamination` 是业务先验，不是模型自动发现的真实异常率。
- 模块只接收 Series/DataFrame，不在算法函数内读取固定 CSV，便于未来接入 Prometheus。
