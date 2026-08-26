# Day 93：异常检测高频问题与算法复跑

## Z-score 的优点和限制

优点是简单、快速、无量纲，适合单指标突刺检测。限制是依赖均值和标准差，对极端值敏感，对非正态长尾数据容易误报。

## Rolling Z-score 为什么更适合时序指标？

它使用滑动窗口计算动态均值和标准差，能适应早晚高峰和趋势变化，比全局 Z-score 更不容易被日内周期误导。

## 窗口大小怎么选？

窗口太小会被异常污染，持续故障几分钟后会被当成新常态；窗口太大反应迟钝，接近全局静态基线。工程上可同时计算 5m、15m、1h 多尺度特征。

## Isolation Forest 为什么适合多指标？

它在多维空间中孤立异常点，能发现单指标正常但组合矛盾的场景，例如 QPS 为 0 但 CPU 很高。

## 为什么不用 Accuracy？

AIOps 异常检测极度类不平衡。永远预测正常也可能有 99.9% Accuracy，但 Recall 为 0。应重点看 Precision、Recall、F1。

## 为什么不用复杂深度学习？

实习项目阶段更需要可解释、可复现、低成本的算法。Z-score、Rolling Z-score 和 Isolation Forest 已能覆盖静态阈值、动态基线、多维交叉三类核心问题。

## 代码复跑

`anomaly_review.py` 使用固定随机状态和明确 Ground Truth 构造 40 个样本。其中 3 个样本表现为 CPU 高、延迟高、QPS 为 0 的真实多维异常；索引 2 还包含一次已知冷启动引起的短暂延迟毛刺，但业务未受损，因此标签仍为正常。这个对照点会让全局 Z-score 产生一次误报，避免三种算法在过于简单的样本上全部得到满分。脚本分别执行：

- Global Z-score：使用整段数据的静态均值与标准差。
- Rolling Z-score：只使用当前点之前的窗口，避免把当前异常提前泄漏进基线。
- Isolation Forest：同时使用 CPU、Latency、QPS，识别组合矛盾。

脚本输出完整混淆矩阵 TP、FP、FN、TN，并计算 Precision、Recall、F1、Specificity 和 Accuracy。Accuracy 被保留用于演示类别不平衡陷阱，但算法比较仍以 Precision、Recall 和 F1 为主。

```powershell
cd C:\path\to\aiops-practice\week14_interview_sprint
..\.venv\Scripts\python.exe -B .\day93_anomaly_detection_faq\anomaly_review.py --window 5
```

输出的 `algorithms` 下应包含三种方法；每种方法都有完整混淆矩阵与派生指标。预期全局 Z-score 会因冷启动毛刺出现误报，而 Rolling Z-score 和 Isolation Forest 在该固定样本上保持更高 F1。固定样本是为了复习算法体感，不代表任何生产准确率。

## 高频追问

### Rolling 窗口为什么只看历史点？

若把当前点包含进均值和标准差，异常本身会污染基线并压低 Z-score，产生 masking。在线检测应先用过去窗口评估当前点，再决定是否把它纳入后续基线。

### contamination 有什么风险？

Isolation Forest 的 `contamination` 决定划分阈值。估得过高会强制产生更多异常、增加误报；估得过低会漏报。生产中应通过历史标注、业务成本和稳定性分析选择，而不是固定照抄 1%。

### 为什么延迟数据不能机械套 3-Sigma？

HTTP 延迟通常右偏且长尾，并非对称正态分布。3-Sigma 的 99.7% 解释不再成立，可考虑对数变换、分位数基线、MAD 或专门的长尾模型。

## 面试回答：为什么不用深度学习

当前数据规模和标签质量不足，深度模型的训练、漂移监控和解释成本高于收益。统计基线和 Isolation Forest 已覆盖单指标突刺、动态趋势和多维组合异常，并能在面试和生产 PoC 中清晰解释误报漏报。若后续拥有大规模稳定标签和复杂时序依赖，再评估自编码器或时序模型。

## 验收

- [ ] 能手写 Z-score 公式并解释每个量。
- [ ] 能比较 Global、Rolling 和 iForest 的适用场景。
- [ ] 能用混淆矩阵解释 Precision/Recall/F1。
- [ ] 能说明数据分布、窗口污染和类不平衡风险。
