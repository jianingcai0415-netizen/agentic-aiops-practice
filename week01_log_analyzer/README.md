# Week 01: Python 日志分析

## 本周目标

从非结构化日志出发，完成读取、过滤、错误聚合和 JSON 报告生成，为后续 Logs 检索与 AIOps 根因分析建立最小数据处理能力。

## 核心产出

- 按 `INFO`、`WARN`、`ERROR` 统计日志级别。
- 提取错误日志并剔除正常运行噪声。
- 对错误消息做频次聚合，优先暴露高频故障。
- 生成机器可读的 JSON 摘要，供后续脚本或 Agent 使用。

## 运行方式

在本目录中依次运行：

```powershell
python .\day01_read_log.py
python .\day02_filter_errors.py
python .\day03_count_levels.py
python .\day04_top_errors.py
python .\day05_report_generator.py
```

## 工程理解

日志分析的价值不只是把文本打印出来，而是把高体量、低结构的数据压缩成稳定的数据契约。Week07 的结构化日志、Week08 的上下文压缩和 Week11 的 RCA 证据融合都建立在这项基础能力之上。
