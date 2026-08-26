import numpy as np
import pandas as pd
import csv
import math
import random
from datetime import datetime, timedelta


def limit_value(value: float, min_value: float, max_value: float) -> float:
    if value < min_value:
        return min_value
    if value > max_value:
        return max_value
    return value


def create_metrics_csv(output_path: str = "metrics.csv") -> None:
    random.seed(42)
    start_time = datetime(2026, 7, 1, 0, 0, 0)
    rows = []
    for i in range(120):
        timestamp = start_time + timedelta(minutes=i)
        # QPS 模拟业务流量：有周期波动，也有随机波动
        qps_base = 180 + 40 * math.sin(i / 12)
        qps = qps_base + random.uniform(-15, 15)
        # CPU 通常受 QPS 影响，但也有自身波动
        cpu = 30 + qps * 0.08 + random.uniform(-5, 5)
        # Memory 通常比 CPU 平稳，这里模拟轻微上升趋势
        memory = 55 + i * 0.03 + random.uniform(-2, 2)
        # Latency 通常受 QPS 和 CPU 共同影响
        latency = 40 + qps * 0.25 + cpu * 0.5 + random.uniform(-8, 8)
        error_rate = 0.005 + random.uniform(0, 0.01)
        # 人为制造几个异常区间，方便后面观察
        if 50 <= i <= 55:
            cpu += 35

        if 75 <= i <= 80:
            latency += 120

        if 90 <= i <= 95:
            error_rate += 0.08
        row = {
            "timestamp": timestamp.isoformat(sep=" ", timespec="seconds"),
            "cpu": round(limit_value(cpu, 0, 100), 2),
            "memory": round(limit_value(memory, 0, 100), 2),
            "qps": round(max(qps, 0), 2),
            "latency": round(max(latency, 0), 2),
            "error_rate": round(limit_value(error_rate, 0, 1), 4),
        }
        rows.append(row)
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["timestamp", "cpu", "memory", "qps", "latency", "error_rate"]
        writer = csv.DictWriter(
            f, fieldnames=fieldnames
        )  # fieldname作为参数规定表头第一行，即每个列

        writer.writeheader()
        writer.writerows(rows)

    print(f"已生成 {output_path}")


def observe_metrics(file_path: str = "metrics.csv") -> None:
    df = pd.read_csv(file_path)
    print("\n一、DataFrame 基本认识")
    print("df 的类型：", type(df))
    print("数据行数和列数：", df.shape)  # shape 返回 (行数, 列数) 元组
    print("所有列名：", df.columns.tolist())
    # df.columns.tolist()等价list(df.columns)
    # 因为df.columns出来的结果是Index(['timestamp', 'cpu', 'memory', 'qps', 'latency', 'error_rate'], dtype='object')

    print("\n二、Series 示例")
    cpu_series = df["cpu"]
    print("df['cpu'] 的类型：", type(cpu_series))
    print("CPU 前 5 个值：")
    print(
        cpu_series.head()
    )  # 括号内无参数，默认返回前 5 行。加括号 () 表示“执行这个动作

    print("\n三、head()：观察前 5 行")
    print(df.head())

    print("\n四、info()：观察字段类型和缺失情况")
    print(df.info())  # info() 打印列类型和非空数量

    print("\n五、describe()：观察数值列统计信息")
    print(df.describe())  # describe() 计算数值列的统计值

    print("\n六、机器学习视角理解")
    feature_columns = ["cpu", "memory", "qps", "latency", "error_rate"]
    first_sample = df.loc[0, feature_columns]
    # df.loc[行, 列] 的列位置传入一个列表（如 feature_columns）时：
    # 返回的类型是 Series（因为取出的是一条线：1行 × N列）。
    # 顺序严格按照列表里的顺序排列，而不是按照原 DataFrame 的列顺序

    print("特征列：", feature_columns)
    print("第 1 行样本：")
    print(first_sample)

    print("\n七、简单极值观察")
    print("CPU 最大值：", df["cpu"].max())
    print("Latency 最大值：", df["latency"].max())
    print("Error Rate 最大值：", df["error_rate"].max())

    print("\nCPU 最大值所在行：")
    print(df.loc[df["cpu"].idxmax()])  # idxmax() 返回 最大值所在的行标签（索引号）

    print("\nLatency 最大值所在行：")
    print(df.loc[df["latency"].idxmax()])

    print("\nError Rate 最大值所在行：")
    print(df.loc[df["error_rate"].idxmax()])


if __name__ == "__main__":
    create_metrics_csv()
    observe_metrics()
