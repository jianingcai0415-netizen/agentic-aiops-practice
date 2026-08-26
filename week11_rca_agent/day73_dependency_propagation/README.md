# Day 73：服务依赖与故障传播

## 今日目标

利用服务拓扑解释级联故障：当上游 A 与下游 B 同时异常，且 A 明确依赖 B 时，提高 B 作为根因的优先级，避免把首先报警的上游服务当成真正故障源。

## 核心理论

拓扑是一个有向图：边 `A -> B` 表示 A 调用 B。若 B 延迟升高，A 的线程会等待 B，于是 A 的延迟、并发数和超时也会升高。这时 A 是症状暴露点，B 才可能是传播源。

RCA 中常用两种方向：

- 沿下游遍历：寻找当前告警服务依赖的异常节点，定位根因候选。
- 沿上游回溯：计算哪些调用方会受影响，评估爆炸半径。

项目通过 `visited` 集合和最大深度限制避免拓扑环造成死循环。生产 CMDB 并不总是准确，因此拓扑只能约束搜索空间，仍需 Metrics、Logs 和 Traces 交叉验证。

## 对应代码

- `rca_core/topology.py`
  - `get_downstream_chain()`：广度优先遍历下游。
  - `metric_signals()`：把原始黄金指标转成离散信号。
  - `analyze_propagation()`：比较告警节点和下游节点状态。
- `demo_propagation.py`：打印依赖链、异常节点和传播判断。
- `tests/test_topology.py`：验证异常数据库应比受害上游获得更高根因优先级。

## 运行方式

```powershell
cd C:\path\to\aiops-practice\week11_rca_agent
..\.venv\Scripts\python.exe -B -m day73_dependency_propagation.demo_propagation --service service_a
..\.venv\Scripts\python.exe -B -m pytest .\tests\test_topology.py -q -p no:cacheprovider
```

预期输出应列出 `service_a` 的下游链，并指出哪个下游节点存在延迟、错误率或资源饱和信号。

## 面试复盘

问题：服务拓扑在 RCA 中有什么价值？

回答：它提供真实的物理调用边，把大模型或规则的搜索范围限制在可能传播故障的节点上。没有拓扑，系统只能在所有服务中做相关性猜测；有拓扑后，可以沿关键依赖逐层下钻，并用上游关系评估影响范围。不过拓扑不是因果证据本身，还要结合 Trace 耗时和日志错误确认。

## 生产升级

静态 JSON 可替换为 CMDB、Kubernetes Service Discovery 或 OpenTelemetry Trace 自动生成的动态图。还应记录边的协议、超时、重试和熔断策略，因为这些参数决定故障传播强度。
