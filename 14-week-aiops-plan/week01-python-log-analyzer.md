# 第 1 周：Python 工程基础与日志分析工具

## 本周目标

从「懂 Python 基本语法」过渡到「能独立写一个小型命令行工具」。本周重点是文件读写、字符串处理、字典计数、函数拆分和 README 表达。

## 第 1 天：建立项目和读取日志

- 知识：路径、文件读取、`with open()`、`for line in file`、`.strip()`。
- 任务：创建 `week01_log_analyzer/`，新增 `main.py`、`sample.log`、`README.md`。
- 编码：读取 `sample.log`，逐行打印日志内容。
- 验收：运行 `python main.py` 后，终端能完整输出日志文件每一行。
- 复盘：解释为什么推荐使用 `with open()`。

## 第 2 天：统计日志级别

- 知识：`if` 判断、字符串包含、字典计数、函数返回值。
- 任务：统计 `INFO`、`WARN`、`ERROR` 数量。
- 编码：实现 `count_log_levels(file_path: str) -> dict`。
- 验收：输出类似 `{"INFO": 2, "WARN": 1, "ERROR": 2}`。
- 复盘：解释 `dict.get(key, 0)` 的作用。

## 第 3 天：提取错误日志

- 知识：列表、函数拆分、文件写入。
- 任务：把所有包含 `ERROR` 的日志保存到 `error_logs.txt`。
- 编码：实现 `read_log_lines()` 和 `filter_error_logs()`。
- 验收：运行后生成 `error_logs.txt`，里面只有错误日志。
- 复盘：说明函数输入和输出分别是什么。

## 第 4 天：统计高频错误

- 知识：字符串切分、`split()`、排序、Top N。
- 任务：统计最常见的错误消息。
- 编码：从 `ERROR` 后面提取错误内容，统计出现次数。
- 验收：输出错误消息 Top 5。
- 复盘：解释 `line.split("ERROR", 1)` 为什么比普通 `split()` 更安全。

## 第 5 天：输出 JSON 报告

- 知识：`json` 模块、嵌套数据结构、报告格式设计。
- 任务：生成 `report.json`。
- 编码：报告包含总行数、级别统计、错误 Top N、错误日志文件路径。
- 验收：`report.json` 能被 VSCode 正常格式化查看。
- 复盘：说明为什么工程项目喜欢输出 JSON。

## 第 6 天：加入命令行参数

- 知识：`argparse`、默认参数、用户输入。
- 任务：支持 `python main.py --input sample.log --output report.json`。
- 编码：把文件路径从硬编码改成命令行参数。
- 验收：换一个日志文件名也能正常分析。
- 复盘：解释命令行参数和代码写死路径的区别。

## 第 7 天：整理 README 和重写核心逻辑

- 知识：项目说明、使用示例、复盘表达。
- 任务：完善 README，并不看原代码重写一次核心逻辑。
- 编码：至少重写 `count_log_levels()` 和 `filter_error_logs()`。
- 验收：README 包含功能、安装、运行命令、输入输出示例。
- 复盘：用 1 分钟讲清楚这个工具解决什么问题。
