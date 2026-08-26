import csv
import math
import random
from datetime import datetime, timedelta

import pandas as pd

TOTAL_DAYS = 7
MINUTES_PER_DAY = 24 * 60
TOTAL_MINUTES = TOTAL_DAYS * MINUTES_PER_DAY


def limit_value(value: float, min_value: float, max_value: float) -> float:
    if value < min_value:
        return min_value
    if value > max_value:
        return max_value
    return value


def get_daily_cycle(minute_of_day: int) -> float:
    """
    构造日周期。

    目标：
    - 凌晨流量低
    - 下午流量高
    - 整体呈周期性波动
    """
    radians = (
        2 * math.pi * (minute_of_day - 8 * 60) / MINUTES_PER_DAY
    )  # math.pi就是圆周率，这里把八点设为原点
    return (math.sin(radians) + 1) / 2


def get_weekday_factor(day_index: int) -> float:
    """
    构造周周期。

    假设：
    - 前 5 天是工作日，流量较高
    - 第 6、7 天是周末，流量较低
    """
    if day_index in [5, 6]:
        return 0.65
    return 1.0


def build_normal_metrics(timestamp: datetime, index: int) -> dict:
    day_index = index // MINUTES_PER_DAY  # //地板除，除完的商向下取整
    minute_of_day = index % MINUTES_PER_DAY

    daily_cycle = get_daily_cycle(minute_of_day)
    weekday_factor = get_weekday_factor(day_index)

    # QPS = 基线 + 日周期 + 周周期 + 白噪音
    qps = 80 + 260 * daily_cycle * weekday_factor + random.uniform(-12, 12)

    # CPU 与 QPS 有一定正相关，但不完全相同
    cpu = 18 + qps * 0.16 + random.uniform(-4, 4)

    # Memory 正常情况下缓慢波动
    memory = (
        55
        + 2 * math.sin(2 * math.pi * minute_of_day / MINUTES_PER_DAY)
        + random.uniform(-1.5, 1.5)
    )

    # Latency 与 QPS、CPU 相关
    latency = 35 + qps * 0.08 + cpu * 0.35 + random.uniform(-6, 6)

    # Error Rate 正常情况下很低
    error_rate = 0.002 + random.uniform(0, 0.006)

    return {
        "timestamp": timestamp.isoformat(sep=" ", timespec="seconds"),
        "cpu": round(limit_value(cpu, 0, 100), 2),
        "memory": round(limit_value(memory, 0, 100), 2),
        "qps": round(max(qps, 0), 2),
        "latency": round(max(latency, 0), 2),
        "error_rate": round(limit_value(error_rate, 0, 1), 4),
        "is_anomaly": 0,
        "anomaly_type": "normal",
        "anomaly_scope": "normal",
    }


def inject_anomalies(row: dict, timestamp: datetime) -> dict:
    """
    注入三类典型异常：

    1. spike：点异常，短时间突刺
    2. level_shift：区间异常，整体水位抬高
    3. contextual_breakdown：关联性异常，指标组合关系崩塌
    """

    # 异常 1：第 2 天 14:05，CPU 和延迟短暂尖峰
    if timestamp == datetime(2026, 7, 2, 14, 5):
        row["cpu"] = round(limit_value(row["cpu"] + 45, 0, 100), 2)
        row["latency"] = round(row["latency"] * 4, 2)
        row["error_rate"] = round(limit_value(row["error_rate"] + 0.04, 0, 1), 4)
        row["is_anomaly"] = 1
        row["anomaly_type"] = "spike_cpu_latency"
        row["anomaly_scope"] = "point"

    # 异常 2：第 4 天 10:00 到 12:00，内存持续升高，模拟内存泄漏
    if datetime(2026, 7, 4, 10, 0) <= timestamp <= datetime(2026, 7, 4, 12, 0):
        minutes_from_start = int(
            (timestamp - datetime(2026, 7, 4, 10, 0)).total_seconds() // 60
        )
        row["memory"] = round(
            limit_value(row["memory"] + minutes_from_start * 0.25, 0, 100),
            2,
        )
        row["is_anomaly"] = 1
        row["anomaly_type"] = "memory_leak_level_shift"
        row["anomaly_scope"] = "interval"

    # 异常 3：第 5 天 15:00 到 15:20，延迟整体抬高，模拟下游依赖变慢
    if datetime(2026, 7, 5, 15, 0) <= timestamp <= datetime(2026, 7, 5, 15, 20):
        row["latency"] = round(row["latency"] + 160, 2)
        row["error_rate"] = round(limit_value(row["error_rate"] + 0.03, 0, 1), 4)
        row["is_anomaly"] = 1
        row["anomaly_type"] = "downstream_latency_level_shift"
        row["anomaly_scope"] = "interval"

    # 异常 4：第 6 天 09:30 到 09:45，QPS 降低但错误率升高，模拟网关或上游异常
    if datetime(2026, 7, 6, 9, 30) <= timestamp <= datetime(2026, 7, 6, 9, 45):
        row["qps"] = round(row["qps"] * 0.08, 2)
        row["error_rate"] = round(0.85 + random.uniform(0, 0.1), 4)
        row["latency"] = round(row["latency"] + random.uniform(20, 40), 2)
        row["is_anomaly"] = 1
        row["anomaly_type"] = "contextual_qps_drop_error_spike"
        row["anomaly_scope"] = "interval"

    # 异常 5：第 7 天 18:10 到 18:13，短暂流量洪峰，模拟 CC 攻击
    if datetime(2026, 7, 7, 18, 10) <= timestamp <= datetime(2026, 7, 7, 18, 13):
        row["qps"] = round(row["qps"] * 3.5, 2)
        row["cpu"] = round(limit_value(row["cpu"] + 35, 0, 100), 2)
        row["latency"] = round(row["latency"] * 3, 2)
        row["error_rate"] = round(limit_value(row["error_rate"] + 0.12, 0, 1), 4)
        row["is_anomaly"] = 1
        row["anomaly_type"] = "traffic_spike_cc_attack"
        row["anomaly_scope"] = "interval"

    return row


def generate_metrics(
    output_path: str = "metrics_7d_with_anomalies.csv",
) -> None:
    random.seed(42)

    start_time = datetime(2026, 7, 1, 0, 0, 0)
    rows = []

    for index in range(TOTAL_MINUTES):
        timestamp = start_time + timedelta(minutes=index)

        row = build_normal_metrics(timestamp, index)
        row = inject_anomalies(row, timestamp)

        rows.append(row)

    fieldnames = [
        "timestamp",
        "cpu",
        "memory",
        "qps",
        "latency",
        "error_rate",
        "is_anomaly",
        "anomaly_type",
        "anomaly_scope",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"metrics saved to {output_path}")
    print(f"total rows: {len(rows)}")


def save_anomaly_events(
    input_path: str = "metrics_7d_with_anomalies.csv",
    output_path: str = "anomaly_events.csv",
) -> None:
    df = pd.read_csv(input_path)

    anomaly_df = df[df["is_anomaly"] == 1]

    summary = (
        anomaly_df.groupby(["anomaly_type", "anomaly_scope"])
        .agg(
            start_time=("timestamp", "min"),
            end_time=("timestamp", "max"),
            rows=("timestamp", "count"),
        )
        .reset_index()
    )

    summary.to_csv(output_path, index=False)

    print(f"anomaly events saved to {output_path}")
    print(summary)


def inspect_generated_data(
    input_path: str = "metrics_7d_with_anomalies.csv",
) -> None:
    df = pd.read_csv(input_path)

    print("\n一、数据前 5 行")
    print(df.head())

    print("\n二、基础统计信息")
    print(df[["cpu", "memory", "qps", "latency", "error_rate"]].describe())

    print("\n三、异常样本数量")
    print(df["is_anomaly"].value_counts())

    print("\n四、异常类型分布")
    print(df["anomaly_type"].value_counts())

    print("\n五、点异常数量")
    print((df["anomaly_scope"] == "point").sum())

    print("\n六、区间异常数量")
    print((df["anomaly_scope"] == "interval").sum())


def print_learning_notes() -> None:
    print("\n学习复盘：")
    print("1. 正常指标不是水平直线，而是由周期性和白噪音共同构成。")
    print("2. 日周期可以模拟业务高峰和低谷，周周期可以模拟工作日和周末差异。")
    print("3. 点异常是单个时间点的剧烈偏离，例如 CPU 或 latency 突刺。")
    print("4. 区间异常是一段时间内整体形态异常，例如内存泄漏或延迟水位抬高。")
    print("5. 关联性异常需要同时观察多个指标，例如 QPS 下降但错误率升高。")
    print("6. 后续异常检测算法可以用 is_anomaly 作为真实标签进行评估。")


if __name__ == "__main__":
    generate_metrics()
    save_anomaly_events()
    inspect_generated_data()
    print_learning_notes()
