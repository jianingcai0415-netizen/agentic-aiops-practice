第 3 周：数据分析与机器学习基础
项目目标
本周围绕 AIOps 场景下的指标数据分析展开，完成了一条从模拟指标数据生成、脏数据清洗、趋势可视化、机器学习基础理解、评估指标计算，到时间序列特征工程的小型数据分析流程。
本周重点不是追求复杂模型，而是理解机器学习前的数据准备过程：
原始指标数据
  -> 数据读取与观察
  -> 脏数据清洗
  -> 时间序列可视化
  -> 机器学习基础概念
  -> 评估指标计算
  -> 时间窗口特征工程
  -> 分析报告总结
项目文件
week03_ml_basics/
  day15_create_metrics.py
  day16_clean_data.py
  day17_plot_trends.py
  day18_ml_split_demo.py
  day19_eval_metrics.py
  day20_feature_engineering.py
  README.md

  metrics.csv
  metrics_dirty.csv
  metrics_clean.csv
  metrics_features.csv

  quick_cpu_trend.png
  metric_trends.png
  metric_trends_with_anomalies.png
运行顺序
python day15_create_metrics.py
python day16_clean_data.py
python day17_plot_trends.py
python day18_ml_split_demo.py
python day19_eval_metrics.py
python day20_feature_engineering.py
数据字段说明
本周使用模拟生成的服务监控指标数据。每一行代表系统在某一分钟的状态快照。
字段名	        含义	        类型	    说明
timestamp	    采集时间	    datetime	每分钟采集一次
cpu	CPU         使用率	        float	    范围通常为 0 到 100
memory	        内存使用率	    float	    相比 CPU 更平稳，可能体现缓慢上升趋势
qps	            每秒请求数	    float	    反映业务流量压力
latency	        请求延迟	    float	    单位为 ms，延迟升高可能代表系统拥堵或下游依赖异常
error_rate	    错误率	        float	    正常情况下接近 0，异常时会明显升高

第 15 天：pandas 数据读取和观察
第 15 天完成了模拟指标数据生成，并使用 pandas 读取和观察数据。
核心工作：
使用 Python 生成 metrics.csv
使用 pd.read_csv() 读取 CSV 文件
理解 DataFrame 和 Series
使用 head() 查看前几行数据
使用 info() 查看字段类型和缺失情况
使用 describe() 查看统计信息
关键理解：
DataFrame 是二维表格。
Series 是 DataFrame 中的一列。
每一列是一个特征。
每一行是一个样本。
在 AIOps 中，一行指标数据代表某一时刻系统的一次状态快照。
第 16 天：数据清洗和缺失值处理
第 16 天人为制造了脏数据，并完成清洗流程。
制造的脏数据包括：
缺失值：None
错误时间：wrong_time
类型错误：Null、bad_value
逻辑错误：CPU 小于 0 或大于 100
极端离群值：异常大的 latency
清洗步骤：
读取 metrics_dirty.csv
  -> 解析 timestamp
  -> 错误时间转为 NaT
  -> 删除无效时间行
  -> 数值列转为 numeric
  -> 非法字符串转为 NaN
  -> 物理边界检查
  -> 极端离群值处理
  -> 按时间排序
  -> 使用 ffill 填充时间序列缺失值
  -> 使用中位数兜底
  -> 输出 metrics_clean.csv
重要代码思想：
pd.to_datetime(..., errors="coerce")
用于把错误时间转成 NaT。
pd.to_numeric(..., errors="coerce")
用于把 "Null"、"bad_value" 这类脏字符串转成 NaN。
ffill()
用于时间序列向前填充，适合监控指标这种连续变化的数据。
清洗后数据从原始 120 行变成 118 行，是因为有 2 行时间戳无效。数值脏数据可以修补，但时间戳无效的数据失去了时间序列意义，因此删除。
第 17 天：可视化指标趋势
第 17 天完成了指标趋势图绘制。
生成图表：
quick_cpu_trend.png
metric_trends.png
metric_trends_with_anomalies.png
图表说明：
![Quick CPU Trend](quick_cpu_trend.png)

![Metric Trends](metric_trends.png)

![Metric Trends With Anomalies](metric_trends_with_anomalies.png)
可视化重点：
使用 pandas plot 快速观察单个指标
使用 matplotlib 绘制多子图
使用 sharex=True 让 CPU、QPS、Latency 共享同一个时间轴
使用 scatter 标记疑似异常点
使用 95% 分位数作为简单异常阈值
观察方式：
如果 QPS、CPU、Latency 同步上升，可能是正常流量压力变大。
如果 QPS 没有上升，但 CPU 突然升高，可能是内部任务、死循环或恶意计算。
如果 Latency 升高，但 CPU 和 QPS 平稳，可能是网络、数据库或下游依赖问题。
第 18 天：机器学习基本概念
第 18 天整理并用代码演示了机器学习基础概念。
核心概念：
概念	说明	AIOps 示例
监督学习	数据有特征 X 和标签 y	根据指标判断正常或异常
无监督学习	数据只有特征 X，没有标签 y	根据正常基线发现异常点
分类	预测离散类别	正常 / 异常
回归	预测连续数值	预测下一分钟 CPU 使用率
聚类	将相似样本分组	将相似服务节点分成不同集群

训练集和测试集：
训练集用于让模型学习规律。
测试集用于检验模型是否真的具备泛化能力。
不能用同一份数据既训练又测试，否则容易过拟合。
AIOps 异常检测常用无监督学习的原因：
真实故障样本很少。
人工标注成本高。
很多故障和攻击是未知类型。
无监督学习可以先学习正常数据分布，再发现偏离正常基线的异常点。
第 19 天：评估指标
第 19 天实现了混淆矩阵和核心评估指标计算。
四个基础概念：
指标	含义	AIOps 场景
TP	真实异常，预测异常	成功告警
FP	真实正常，预测异常	误报
FN	真实异常，预测正常	漏报
TN	真实正常，预测正常	正确保持安静

核心公式：
Precision = TP / (TP + FP)
Recall = TP / (TP + FN)
F1 = 2 * Precision * Recall / (Precision + Recall)
AIOps 复盘：
漏报 FN 的绝对后果更严重，因为真实故障没有被发现，可能导致生产事故。
误报 FP 是长期工程落地的最大阻碍，因为大量误报会造成告警疲劳。
成熟 AIOps 平台需要在保证较高 Recall 的基础上，通过告警收敛、去噪和二次推理提升 Precision。
第 20 天：特征工程入门
第 20 天完成了时间序列特征工程，并输出 metrics_features.csv。
新增特征包括：
特征	含义
rolling_mean	过去窗口内的平均水平，表示基线
rolling_std	过去窗口内的波动程度，表示稳定性
diff	当前值与上一时刻的差值，表示变化速度
gap_from_mean	当前值偏离过去窗口均值的程度

示例特征：
cpu_rolling_mean_5
cpu_rolling_std_5
cpu_diff_1
cpu_gap_from_mean_5

latency_rolling_mean_5
latency_rolling_std_5
latency_diff_1
latency_gap_from_mean_5

qps_rolling_mean_5
qps_rolling_std_5
qps_diff_1
qps_gap_from_mean_5
为什么不能只看单个时间点：
单个时间点只能说明当前状态，无法体现趋势、速度和历史上下文。
CPU 瞬间升高可能只是正常任务，也可能是异常故障。
通过滑动窗口特征，可以判断指标是短暂毛刺、持续高压，还是快速恶化。
对 Agentic AIOps 的意义：
原始指标只能告诉 Agent 当前 CPU 是多少。
窗口特征可以告诉 Agent 当前 CPU 是否突然升高、是否持续异常、是否和 QPS 同步变化。
这些上下文能帮助 Agent 更准确地判断异常原因。
初步异常观察
根据本周生成的数据和图表，可以观察到以下疑似异常：
CPU 异常
模拟数据中存在一段 CPU 突然升高的区间。
可能原因：
突发计算任务
死循环
后台定时任务
恶意计算进程
挖矿程序
判断方式：
如果 CPU 升高同时 QPS 也升高，可能是正常业务流量增长。
如果 CPU 升高但 QPS 没有同步升高，则更像内部故障或非业务负载。
Latency 异常
模拟数据中存在一段 latency 明显升高的区间。
可能原因：
网络抖动
下游数据库变慢
锁等待
服务依赖异常
拒绝服务攻击
判断方式：
如果 latency 升高但 CPU 和 QPS 都较平稳，说明问题可能不在当前服务计算资源，而在网络或下游依赖。
Error Rate 异常
模拟数据中存在错误率升高区间。
可能原因：
服务异常
接口失败
依赖不可用
配置错误
流量异常
判断方式：
如果 error_rate 和 latency 同时升高，可能代表请求变慢后开始失败。
如果 error_rate 单独升高，需要进一步查看日志和错误码。
本周产出
本周最终产出：
metrics.csv
metrics_dirty.csv
metrics_clean.csv
metrics_features.csv
quick_cpu_trend.png
metric_trends.png
metric_trends_with_anomalies.png
README.md
本周掌握能力：
使用 pandas 读取和观察数据
理解 DataFrame / Series / 行 / 列 / 特征 / 样本
处理缺失值、错误数据和异常值
解析时间列并排序
绘制时间序列趋势图
理解监督学习和无监督学习
理解分类、回归、聚类
实现 Precision / Recall / F1
构造滑动窗口特征
从 AIOps 角度解释指标异常
遇到的问题与解决
问题：新版 pandas 不允许向数值列直接写入字符串
例如：
df.loc[20, "qps"] = "Null"
可能会报错。
原因：
qps 原本是数值列，新版 pandas 不允许直接把字符串塞进数值列。
解决：
df["qps"] = df["qps"].astype("object")
df["latency"] = df["latency"].astype("object")
df["timestamp"] = df["timestamp"].astype("object")
然后再制造字符串脏数据，后续用：
pd.to_numeric(..., errors="coerce")
把脏字符串转成 NaN 进行清洗。
第 3 周总结
本周完成了一个面向 AIOps 指标数据分析的小型数据工程流程。
我先模拟生成了包含时间、CPU、内存、QPS、延迟、错误率的指标数据，然后使用 pandas 读取并观察数据结构和统计信息。接着我人为制造缺失值、错误字符串、异常时间和极端离群值，并通过时间解析、数值类型转换、缺失值填充、物理边界裁剪等步骤完成数据清洗。之后我使用 matplotlib 绘制多指标时间序列图，观察 CPU、QPS、Latency 之间的关联变化。
在机器学习基础部分，我理解了监督学习、无监督学习、分类、回归和聚类的区别，并手写了训练集和测试集切分逻辑。随后我实现了混淆矩阵、Precision、Recall 和 F1 指标，理解了 AIOps 场景中误报和漏报的工程影响。最后，我为指标数据构造了滑动窗口均值、标准差、差分和偏离均值等特征，为后续异常检测和 Agentic AIOps 根因分析打基础。
2 分钟讲解稿
本周我做了一个 AIOps 指标数据分析练习。首先，我模拟生成了一份服务监控指标数据，每一行代表某一分钟的系统状态，字段包括 CPU、内存、QPS、延迟和错误率。然后我用 pandas 读取数据，通过 head()、info() 和 describe() 观察数据结构、字段类型和统计分布。
接着，我人为制造了缺失值、错误字符串、错误时间和极端异常值，模拟真实监控系统中可能出现的脏数据。清洗时，我先把时间列转成 datetime，把非法时间变成 NaT 并删除；再把数值列转成 numeric，把错误字符串变成 NaN；最后使用时间序列向前填充、中位数兜底和物理边界裁剪，得到干净的 metrics_clean.csv。
之后，我使用 matplotlib 画出 CPU、QPS 和 Latency 的趋势图，并用共享时间轴观察它们之间的关联。如果 QPS 没升高但 CPU 突然升高，可能不是正常业务流量，而是内部任务、死循环或恶意计算。如果 Latency 升高但 CPU 和 QPS 平稳，则可能是网络或下游依赖问题。
最后，我学习了机器学习基础概念，理解了监督学习和无监督学习的区别，并实现了 Precision、Recall、F1 等评估指标。第 20 天我又构造了滑动窗口均值、标准差、差分等时间序列特征。相比只看单个时间点，这些特征能表达趋势、波动和变化速度，更适合后续异常检测和大模型 Agent 做根因分析。