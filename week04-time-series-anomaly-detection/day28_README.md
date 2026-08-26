# Agentic AIOps 时序指标异常检测模块

## 项目简介

本项目是一个面向 Agentic AIOps 场景的轻量级时序指标异常检测模块。

项目围绕微服务监控指标展开，完成了从模拟指标数据生成、异常注入、异常检测算法实现、算法效果对比，到模块化封装的完整流程。核心目标是为后续大模型 Agent 提供可调用的异常检测 Tool，用于辅助告警去噪、异常确认和根因分析。

本项目不是简单的异常检测脚本，而是一个小型 AIOps 算法工程练习：

```text
指标数据生成
  -> 人工注入异常
  -> Z-score / Rolling Z-score / Isolation Forest 检测
  -> Precision / Recall / F1 评估
  -> detector.py 模块化封装
  -> 预留 Prometheus 与 LLM Agent 接入能力
```

## 项目结构

```text
week04-time-series-anomaly-detection/
  day22_generate_anomaly_metrics.py
  day23_zscore_detection.py
  day24_rolling_zscore_detection.py
  day25_isolation_forest.py
  day26_compare_algorithms.py

  day27_metric_anomaly_detection/
    detector.py
    run_detector.py

  metrics_7d_with_anomalies.csv
  anomaly_events.csv

  zscore_metrics_with_scores.csv
  zscore_detected_anomalies.csv

  rolling_zscore_metrics_with_scores.csv
  rolling_zscore_detected_anomalies.csv
  rolling_window_comparison.csv

  iforest_metrics_with_scores.csv
  iforest_detected_anomalies.csv

  algorithm_comparison.csv
  algorithm_comparison.md
  algorithm_recall_by_type.csv
```

## 快速开始

安装依赖：

```bash
pip install pandas scikit-learn matplotlib
```

生成 7 天模拟指标数据：

```bash
python day22_generate_anomaly_metrics.py
```

运行全局 Z-score：

```bash
python day23_zscore_detection.py
```

运行 Rolling Z-score：

```bash
python day24_rolling_zscore_detection.py
```

运行 Isolation Forest：

```bash
python day25_isolation_forest.py
```

对比三种算法效果：

```bash
python day26_compare_algorithms.py
```

运行封装后的检测模块：

```bash
cd day27_metric_anomaly_detection
```

```bash
python run_detector.py --algorithm zscore --metric cpu --threshold 3 --output result_zscore_cpu.csv
```

```bash
python run_detector.py --algorithm rolling_zscore --metric latency --window-size 30 --threshold 3 --output result_rolling_latency.csv
```

```bash
python run_detector.py --algorithm isolation_forest --contamination 0.02 --output result_iforest.csv
```

## 数据说明

本项目生成 7 天分钟级模拟监控数据：

```text
7 天 × 24 小时 × 60 分钟 = 10080 行
```

字段说明：

| 字段 | 含义 |
|---|---|
| timestamp | 指标采集时间 |
| cpu | CPU 使用率 |
| memory | 内存使用率 |
| qps | 每秒请求数 |
| latency | 请求延迟 |
| error_rate | 错误率 |
| is_anomaly | 人工注入的真实异常标签 |
| anomaly_type | 异常类型 |
| anomaly_scope | 点异常或区间异常 |

## 异常注入设计

项目采用“正常基线 + 白噪音 + 周期性 + 异常注入”的方式构造模拟数据，使数据更接近真实 AIOps 场景。

注入的异常包括：

| 异常类型 | 范围 | 时间区间 | 说明 |
|---|---|---|---|
| spike_cpu_latency | point | 2026-07-02 14:05 | CPU 和延迟短时尖峰 |
| memory_leak_level_shift | interval | 2026-07-04 10:00 - 12:00 | 内存泄漏导致持续升高 |
| downstream_latency_level_shift | interval | 2026-07-05 15:00 - 15:20 | 下游依赖变慢导致延迟抬高 |
| contextual_qps_drop_error_spike | interval | 2026-07-06 09:30 - 09:45 | QPS 下降但错误率升高 |
| traffic_spike_cc_attack | interval | 2026-07-07 18:10 - 18:13 | 短时流量洪峰，模拟 CC 攻击 |

## 算法实现

### 全局 Z-score

全局 Z-score 使用整份数据的均值和标准差作为静态基线。

```text
z = (x - mean) / std
```

优点是简单、快速、可解释性强。缺点是无法适应周期性和趋势变化，也容易被极端值污染全局均值和标准差。

### Rolling Z-score

Rolling Z-score 使用当前点之前一段窗口内的均值和标准差作为动态基线。

```text
rolling_z = (x_t - rolling_mean) / rolling_std
```

它更适合时间序列指标，能够捕捉单指标相对近期基线的突变。但窗口大小需要调参，持续异常也可能污染动态基线。

### Isolation Forest

Isolation Forest 是一种无监督异常检测算法。它的核心思想是：异常点通常数量少、位置偏，在随机切分特征空间时更容易被孤立。

它适合多指标异常检测，能够发现 CPU、QPS、Latency、Error Rate 之间罕见的组合关系。但它的解释性弱于 Z-score，需要结合业务上下文和 Agent 推理进一步确认。

## 算法效果对比

本项目使用人工注入的 `is_anomaly` 字段作为 Ground Truth，对三种算法进行评估。

| algorithm | total | true_anomalies | alarm_count | TP | FP | FN | TN | accuracy | precision | recall | f1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global_zscore | 10080 | 163 | 133 | 133 | 0 | 30 | 9917 | 0.997 | 1.0 | 0.816 | 0.8986 |
| rolling_zscore | 10080 | 163 | 44 | 14 | 30 | 149 | 9887 | 0.9822 | 0.3182 | 0.0859 | 0.1353 |
| isolation_forest | 10080 | 163 | 202 | 94 | 108 | 69 | 9809 | 0.9824 | 0.4653 | 0.5767 | 0.5151 |
| dummy_all_normal | 10080 | 163 | 0 | 0 | 0 | 163 | 9917 | 0.9838 | 0.0 | 0.0 | 0.0 |

## 实验结论

当前实验中，全局 Z-score 的 F1 分数最高，Precision 达到 1.0，Recall 达到 0.816。这说明在本轮模拟数据中，很多异常幅度较明显，简单统计方法已经能较好捕捉。

Rolling Z-score 在当前参数下表现较弱，说明窗口大小和阈值仍需要调优。一些持续时间较长的区间异常可能被 rolling window 吸收进动态基线，从而造成漏报。

Isolation Forest 的 F1 为 0.5151，低于全局 Z-score，但它仍然具有重要价值。它能够从多维特征空间中发现罕见组合关系，适合处理 QPS、CPU、Latency、Error Rate 之间的关联性异常。

因此，本项目的结论不是“某个算法永远最好”，而是：

```text
全局 Z-score 适合作为简单、透明的 baseline。
Rolling Z-score 适合单指标动态基线检测，但需要调参。
Isolation Forest 更适合多指标组合异常检测，但需要结合解释性分析。
```

## 为什么不能只看 Accuracy

AIOps 异常检测存在严重类别不平衡。

本项目中：

```text
总数据量：10080
真实异常：163
正常样本：9917
```

如果一个模型永远预测正常，它的 Accuracy 仍然可以达到 0.9838，但 Recall 是 0，说明它一个真实异常都没有抓到。

所以在 AIOps 场景中，Accuracy 很容易误导判断。更应该关注：

```text
Precision：误报控制能力
Recall：漏报控制能力
F1：Precision 和 Recall 的综合平衡
```

## 模块化设计

第 27 天将核心算法封装到了：

```text
day27_metric_anomaly_detection/detector.py
```

核心函数包括：

```text
detect_by_zscore()
detect_by_rolling_zscore()
detect_by_isolation_forest()
labels_to_binary()
build_detection_result()
```

设计原则：

```text
detector.py 不读取 CSV。
detector.py 不解析命令行参数。
detector.py 不绑定 Prometheus。
detector.py 只接收 pandas Series / DataFrame，返回检测结果。
```

主程序：

```text
day27_metric_anomaly_detection/run_detector.py
```

负责读取数据、解析参数、选择算法、调用 detector.py、保存结果和输出评估指标。

这种设计实现了数据采集和异常检测的解耦。未来如果要接入 Prometheus，只需要新增数据采集模块，将 Prometheus 返回的指标 JSON 转成 DataFrame，再复用 detector.py 中的检测函数即可。

## Agentic AIOps 接入思路

本项目中的检测函数可以作为大模型 Agent 的工具：

| Tool | 用途 |
|---|---|
| detect_by_zscore | 快速判断单指标是否偏离长期均值 |
| detect_by_rolling_zscore | 判断单指标是否相对近期动态基线突变 |
| detect_by_isolation_forest | 判断多指标组合是否罕见 |

Agent 可以根据告警上下文选择不同工具：

```text
如果需要快速确认 CPU 是否突刺，可以调用 Rolling Z-score。
如果面对 CPU、QPS、Latency、Error Rate 的组合异常，可以调用 Isolation Forest。
如果检测结果显示高风险异常，再继续调用日志查询、指标查询和服务依赖查询工具进行 RCA。
```

## 当前不足与后续优化

当前不足：

```text
1. Rolling Z-score 参数还需要系统调优。
2. Isolation Forest 的解释性不够强。
3. 当前数据仍是模拟数据，还没有接入真实线上指标。
4. 当前没有按 service / instance 维度建模。
```

后续优化：

```text
1. 接入 Prometheus 实时指标。
2. 增加 P95 / P99 延迟等更真实的服务指标。
3. 按服务、实例、接口维度分别建模。
4. 增加异常贡献特征解释。
5. 将 detector.py 封装为 FastAPI 服务。
6. 将检测模块注册为 LLM Agent Tool，用于自动根因分析。
```

## 3 分钟项目讲解稿

传统监控告警通常依赖静态规则，比如 CPU 超过 90% 就报警。但在真实微服务环境中，指标存在周期性、趋势性和自然波动，静态阈值会带来大量误报，也无法识别缓慢内存泄漏或多指标并发故障。

因此我实现了一个面向 Agentic AIOps 的时序指标异常检测模块。第一层是数据仿真器：我使用日周期、周周期和白噪音生成 7 天分钟级指标数据，并人为注入 CPU 尖峰、内存泄漏、延迟抬升、QPS 下降但错误率升高等典型故障。第二层是异常检测算法：我实现了全局 Z-score、Rolling Z-score 和 Isolation Forest 三类方法，分别覆盖静态基线、动态基线和多指标无监督异常检测。第三层是工程封装：我把核心算法整理到 detector.py 中，让算法函数只接收数据结构，不绑定 CSV 文件或具体数据源。

在评估上，我没有只看 Accuracy，因为 AIOps 异常检测存在严重类别不平衡，永远预测正常也可能获得很高准确率。我重点比较 Precision、Recall 和 F1。当前实验结果中，全局 Z-score 因为异常幅度明显，取得了最高 F1；Rolling Z-score 在当前参数下表现较弱，说明窗口大小和阈值需要调优；Isolation Forest 能处理多维组合异常，但也带来一定误报，需要结合业务上下文进一步解释。

这个模块目前已经具备清晰的输入输出接口。未来如果接入 Prometheus，只需要新增数据采集模块，把线上指标转成 DataFrame，再复用 detector.py 即可。进一步地，这些检测函数可以注册为大模型 Agent 的工具，让 Agent 在收到告警后自动调用异常检测、日志查询和服务依赖查询工具，完成更完整的根因分析。
