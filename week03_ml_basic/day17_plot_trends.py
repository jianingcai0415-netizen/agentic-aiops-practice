import matplotlib.pyplot as plt
import pandas as pd


def load_metrics(input_path: str = "metrics_clean.csv") -> pd.DataFrame:
    df = pd.read_csv(input_path)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    return df


def quick_pandas_plot(df: pd.DataFrame) -> None:
    # pandas plot 适合快速探索数据
    # 设置 timestamp 为索引后，横轴会自然变成时间
    time_indexed_df = df.set_index("timestamp")

    ax = time_indexed_df["cpu"].plot(
        figsize=(12, 4),  # 前宽后高
        title="Quick CPU Trend By Pandas Plot",
    )

    ax.set_xlabel("Time")
    ax.set_ylabel("CPU %")

    plt.tight_layout()
    plt.savefig("quick_cpu_trend.png", dpi=150)
    plt.close()

    print("quick_cpu_trend.png saved")


def plot_multi_metric_trends(df: pd.DataFrame) -> None:
    # fig 是画板，axes 是三张子图
    fig, axes = plt.subplots(
        nrows=3,
        ncols=1,
        figsize=(14, 9),
        sharex=True,
    )

    # 第一张图：CPU
    axes[0].plot(
        df["timestamp"],
        df["cpu"],
        color="tab:blue",
        linewidth=1.5,
        label="CPU",
    )
    axes[0].set_title("CPU Trend")
    axes[0].set_ylabel("CPU %")
    axes[0].legend(loc="upper right")
    axes[0].grid(True, alpha=0.3)

    # 第二张图：QPS
    axes[1].plot(
        df["timestamp"],
        df["qps"],
        color="tab:green",
        linewidth=1.5,
        label="QPS",
    )
    axes[1].set_title("QPS Trend")
    axes[1].set_ylabel("QPS")
    axes[1].legend(loc="upper right")
    axes[1].grid(True, alpha=0.3)

    # 第三张图：Latency
    axes[2].plot(
        df["timestamp"],
        df["latency"],
        color="tab:red",
        linewidth=1.5,
        label="Latency",
    )
    axes[2].set_title("Latency Trend")
    axes[2].set_ylabel("Latency ms")
    axes[2].set_xlabel("Time")
    axes[2].legend(loc="upper right")
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("metric_trends.png", dpi=150)
    plt.close()

    print("metric_trends.png saved")


def plot_with_anomaly_marks(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(
        nrows=3,
        ncols=1,
        figsize=(14, 9),
        sharex=True,
    )

    cpu_threshold = df["cpu"].quantile(0.95)
    latency_threshold = df["latency"].quantile(0.95)

    high_cpu = df[df["cpu"] >= cpu_threshold]
    high_latency = df[df["latency"] >= latency_threshold]

    axes[0].plot(df["timestamp"], df["cpu"], color="tab:blue", label="CPU")
    axes[0].scatter(
        high_cpu["timestamp"],
        high_cpu["cpu"],
        color="orange",
        s=35,  # 散点面积
        label="High CPU",
    )
    axes[0].axhline(  # Axis Horizontal Line
        cpu_threshold,
        color="orange",
        linestyle="--",
        linewidth=1,
        label="CPU 95% threshold",
    )
    axes[0].set_title("CPU Spike Detection")
    axes[0].set_ylabel("CPU %")
    axes[0].legend(loc="upper right")
    axes[0].grid(True, alpha=0.3)  # alpha透明度

    axes[1].plot(df["timestamp"], df["qps"], color="tab:green", label="QPS")
    axes[1].set_title("QPS Context")
    axes[1].set_ylabel("QPS")
    axes[1].legend(loc="upper right")
    axes[1].grid(True, alpha=0.3)

    axes[2].plot(df["timestamp"], df["latency"], color="tab:red", label="Latency")
    axes[2].scatter(
        high_latency["timestamp"],
        high_latency["latency"],
        color="purple",
        s=35,
        label="High Latency",
    )
    axes[2].axhline(
        latency_threshold,
        color="purple",
        linestyle="--",
        linewidth=1,
        label="Latency 95% threshold",
    )
    axes[2].set_title("Latency Spike / Plateau Detection")
    axes[2].set_ylabel("Latency ms")
    axes[2].set_xlabel("Time")
    axes[2].legend(loc="upper right")
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("metric_trends_with_anomalies.png", dpi=150)
    plt.close()

    print("metric_trends_with_anomalies.png saved")


def print_basic_diagnosis(df: pd.DataFrame) -> None:
    cpu_max_row = df.loc[df["cpu"].idxmax()]
    latency_max_row = df.loc[df["latency"].idxmax()]

    correlation = df[["cpu", "qps", "latency"]].corr()
    # 内层["cpu", "qps", "latency"]从原 DataFrame 中复制出一个新的子 DataFrame，只包含这三列
    # corr() ：Pandas 内置的皮尔逊相关系数（Pearson Correlation Coefficient） 计算方法，两两配对计算

    print("\n一、CPU 峰值位置")
    print(cpu_max_row[["timestamp", "cpu", "qps", "latency"]])

    print("\n二、Latency 峰值位置")
    print(latency_max_row[["timestamp", "cpu", "qps", "latency"]])

    print("\n三、CPU / QPS / Latency 相关性")
    print(correlation)

    print("\n四、观察提示")
    print("1. 如果 CPU 突然升高，但 QPS 没有同步升高，要警惕非业务负载。")
    print("2. 如果 Latency 升高，但 CPU 和 QPS 都平稳，要怀疑网络或下游依赖。")
    print("3. 如果 QPS、CPU、Latency 同步上升，可能是正常流量压力变大。")


if __name__ == "__main__":
    metrics_df = load_metrics()

    quick_pandas_plot(metrics_df)
    plot_multi_metric_trends(metrics_df)
    plot_with_anomaly_marks(metrics_df)
    print_basic_diagnosis(metrics_df)
