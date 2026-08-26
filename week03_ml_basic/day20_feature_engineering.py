import pandas as pd

WINDOW_SIZE = 5


def load_metrics(input_path: str = "metrics_clean.csv") -> pd.DataFrame:
    df = pd.read_csv(input_path)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    return df


def add_window_features(
    df: pd.DataFrame, metric: str, window: int = WINDOW_SIZE
) -> pd.DataFrame:
    rolling_data = df[metric].rolling(window=window, min_periods=1)
    # .rolling(...)：这是 Pandas 提供的窗口生成器。
    # 它返回的是一个 Rolling 对象（不是数字，也不是列表），这个对象内部存储了“如何切分数据”的规则，但还没有开始计算
    # window = 5，包含当前行，往前推 4 行的数据
    # min_periods=1 告诉 Pandas：“哪怕窗口里只有 1 个有效数字，也给我算；不要因为数据不够就返回 NaN”

    df[f"{metric}_rolling_mean_{window}"] = rolling_data.mean()  # 滑动平均值
    df[f"{metric}_rolling_std_{window}"] = rolling_data.std()
    df[f"{metric}_diff_1"] = df[metric].diff(periods=1)
    # diff(periods=1) 是 Pandas 中专门用于计算时间序列“增量”的核心方法。它的物理含义：当前时刻的数据 减去 之前某个时刻的数据

    # 当前值与过去窗口均值的差距
    df[f"{metric}_gap_from_mean_{window}"] = (
        df[metric] - df[f"{metric}_rolling_mean_{window}"]
    )

    return df


def add_all_features(df: pd.DataFrame) -> pd.DataFrame:
    metrics = ["cpu", "memory", "qps", "latency", "error_rate"]

    for metric in metrics:
        df = add_window_features(df, metric)

    # 第一行没有上一时刻，所以 diff 和 std 可能是 NaN，统一填 0
    df = df.fillna(0)

    return df


def add_simple_diagnosis_flags(df: pd.DataFrame) -> pd.DataFrame:
    cpu_diff_threshold = df["cpu_diff_1"].quantile(0.95)
    latency_std_threshold = df["latency_rolling_std_5"].quantile(0.95)
    qps_diff_threshold = df["qps_diff_1"].quantile(0.50)

    df["cpu_sudden_spike"] = (
        df["cpu_diff_1"] >= cpu_diff_threshold
    )  # df["x"]里面x有就代入没有就自动建

    df["latency_unstable"] = df["latency_rolling_std_5"] >= latency_std_threshold

    df["cpu_high_but_qps_not_growing"] = (df["cpu_gap_from_mean_5"] > 20) & (
        df["qps_diff_1"] <= qps_diff_threshold
    )

    return df


def print_feature_examples(df: pd.DataFrame) -> None:
    print("\n一、前 10 行特征示例")
    columns = [
        "timestamp",
        "cpu",
        "cpu_rolling_mean_5",
        "cpu_rolling_std_5",
        "cpu_diff_1",
        "cpu_gap_from_mean_5",
    ]
    print(df[columns].head(10))

    print("\n二、CPU 突增最明显的一行")
    cpu_spike_row = df.loc[df["cpu_diff_1"].idxmax()]
    print(
        cpu_spike_row[
            [
                "timestamp",
                "cpu",
                "cpu_rolling_mean_5",
                "cpu_rolling_std_5",
                "cpu_diff_1",
                "qps",
                "qps_diff_1",
                "cpu_high_but_qps_not_growing",
            ]
        ]
    )

    print("\n三、Latency 波动最明显的一行")
    latency_unstable_row = df.loc[df["latency_rolling_std_5"].idxmax()]
    print(
        latency_unstable_row[
            [
                "timestamp",
                "latency",
                "latency_rolling_mean_5",
                "latency_rolling_std_5",
                "latency_diff_1",
                "qps",
                "cpu",
                "latency_unstable",
            ]
        ]
    )


def print_agent_context(df: pd.DataFrame) -> None:
    suspicious_rows = df[df["cpu_high_but_qps_not_growing"]]
    # 等价于df[df["cpu_high_but_qps_not_growing"] == True]，返回那些true的行

    print("\n四、Agentic AIOps 诊断上下文示例")

    if suspicious_rows.empty:
        print("当前没有发现明显的 CPU 异常但 QPS 未同步增长的情况。")
        return

    row = suspicious_rows.iloc[0]  # 取物理位置上的第0行，与索引标签loc相区分

    message = f"""
当前时间：{row["timestamp"]}

当前 CPU：{row["cpu"]:.2f}%
过去 5 分钟 CPU 均值：{row["cpu_rolling_mean_5"]:.2f}%
过去 5 分钟 CPU 波动率：{row["cpu_rolling_std_5"]:.2f}
CPU 较上一分钟变化：{row["cpu_diff_1"]:.2f}

当前 QPS：{row["qps"]:.2f}
QPS 较上一分钟变化：{row["qps_diff_1"]:.2f}

诊断提示：
CPU 明显高于过去窗口均值，但 QPS 没有同步增长。
这说明 CPU 上升可能不是正常业务流量导致的。
需要优先排查内部死循环、后台任务、GC 抖动、恶意计算或挖矿进程。
"""
    print(message)


def save_features(
    df: pd.DataFrame,
    output_path: str = "metrics_features.csv",
) -> None:
    df.to_csv(output_path, index=False)
    print(f"\nfeatures saved to {output_path}")


if __name__ == "__main__":
    metrics_df = load_metrics()

    metrics_df = add_all_features(metrics_df)
    metrics_df = add_simple_diagnosis_flags(metrics_df)

    print_feature_examples(metrics_df)
    print_agent_context(metrics_df)

    save_features(metrics_df)
