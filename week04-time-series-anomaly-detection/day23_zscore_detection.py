import pandas as pd

INPUT_PATH = "metrics_7d_with_anomalies.csv"
SCORE_OUTPUT_PATH = "zscore_metrics_with_scores.csv"
ANOMALY_OUTPUT_PATH = "zscore_detected_anomalies.csv"

NUMERIC_COLUMNS = ["cpu", "memory", "qps", "latency", "error_rate"]


def load_metrics(file_path: str = INPUT_PATH) -> pd.DataFrame:
    df = pd.read_csv(file_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    return df


def add_zscore_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Z-score 公式：

        z = (x - mean) / std

    含义：
    当前值距离正常均值有多少个标准差。
    """

    for col in NUMERIC_COLUMNS:
        mean_value = df[col].mean()
        std_value = df[col].std()

        if std_value == 0:
            df[f"{col}_zscore"] = 0
        else:
            df[f"{col}_zscore"] = (df[col] - mean_value) / std_value

    return df


def detect_by_zscore(
    df: pd.DataFrame,
    threshold: float = 3.0,
) -> pd.DataFrame:
    """
    如果任意一个指标的 |z-score| 超过 threshold，
    就认为这一行是异常。
    """

    anomaly_flag_columns = []

    for col in NUMERIC_COLUMNS:
        z_col = f"{col}_zscore"
        flag_col = f"{col}_zscore_anomaly"

        df[flag_col] = df[z_col].abs() > threshold
        anomaly_flag_columns.append(flag_col)

    df["zscore_pred_anomaly"] = (
        df[anomaly_flag_columns].any(axis=1).astype(int)
    )  # .astype(int)：把 True/False 强制转换成整数 1/0

    return df


def evaluate_detection(df: pd.DataFrame) -> dict:
    """
    使用第 22 天生成的 is_anomaly 字段作为真实标签。
    """

    y_true = df["is_anomaly"]
    y_pred = df["zscore_pred_anomaly"]

    tp = ((y_true == 1) & (y_pred == 1)).sum()
    fp = ((y_true == 0) & (y_pred == 1)).sum()
    fn = ((y_true == 1) & (y_pred == 0)).sum()
    tn = ((y_true == 0) & (y_pred == 0)).sum()

    precision = tp / (tp + fp) if tp + fp != 0 else 0
    recall = tp / (tp + fn) if tp + fn != 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall != 0 else 0

    return {
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def compare_thresholds(df: pd.DataFrame) -> None:
    """
    对比不同 threshold 的效果。

    threshold 越低：
    - 更敏感
    - Recall 可能升高
    - FP 误报也可能升高

    threshold 越高：
    - 更保守
    - FP 可能降低
    - FN 漏报可能升高
    """

    print("\n一、不同 Z-score 阈值效果对比")

    thresholds = [2.0, 2.5, 3.0, 3.5, 4.0]

    for threshold in thresholds:
        temp_df = df.copy()

        for col in NUMERIC_COLUMNS:
            flag_col = f"{col}_zscore_anomaly"
            z_col = f"{col}_zscore"
            temp_df[flag_col] = temp_df[z_col].abs() > threshold

        flag_columns = [f"{col}_zscore_anomaly" for col in NUMERIC_COLUMNS]
        temp_df["zscore_pred_anomaly"] = temp_df[flag_columns].any(axis=1).astype(int)

        result = evaluate_detection(temp_df)

        print(
            f"threshold={threshold} | "
            f"precision={result['precision']} | "
            f"recall={result['recall']} | "
            f"f1={result['f1']} | "
            f"TP={result['TP']} FP={result['FP']} FN={result['FN']} TN={result['TN']}"
        )


def print_top_anomalies(df: pd.DataFrame, top_n: int = 10) -> None:
    """
    打印 Z-score 最大的样本，方便观察算法抓到了什么。
    """

    zscore_columns = [f"{col}_zscore" for col in NUMERIC_COLUMNS]

    df["max_abs_zscore"] = df[zscore_columns].abs().max(axis=1)

    top_df = df.sort_values("max_abs_zscore", ascending=False).head(top_n)

    display_columns = [
        "timestamp",
        "cpu",
        "memory",
        "qps",
        "latency",
        "error_rate",
        "max_abs_zscore",
        "is_anomaly",
        "zscore_pred_anomaly",
        "anomaly_type",
        "anomaly_scope",
    ]

    print("\n二、Z-score 最大的样本")
    print(top_df[display_columns])


def print_metric_distribution(df: pd.DataFrame) -> None:
    """
    打印每个指标的均值、标准差、偏度。

    偏度 skew 越大，说明数据越不像正态分布。
    Latency 在真实系统中经常是右偏长尾分布。
    """

    print("\n三、指标分布观察")

    for col in NUMERIC_COLUMNS:
        mean_value = df[col].mean()
        std_value = df[col].std()
        skew_value = df[col].skew()

        print(
            f"{col}: "
            f"mean={mean_value:.4f}, "
            f"std={std_value:.4f}, "
            f"skew={skew_value:.4f}"
        )

    print("\n说明：")
    print("skew 接近 0 时，数据更接近对称分布。")
    print("skew 明显大于 0 时，说明数据右偏，可能存在长尾。")
    print("Latency 常常是长尾分布，因此 Z-score 容易带来误报。")


def demonstrate_outlier_masking(df: pd.DataFrame) -> None:
    """
    演示 Z-score 的异常掩盖问题。

    教学目的：
    因为我们有 is_anomaly 标签，所以可以对比：
    - 全量数据的均值和标准差
    - 只看正常数据的均值和标准差

    真实生产中通常没有 is_anomaly 标签，这里只是为了学习。
    """

    print("\n四、异常值对全局均值和标准差的影响")

    normal_df = df[df["is_anomaly"] == 0]

    for col in NUMERIC_COLUMNS:
        all_mean = df[col].mean()
        all_std = df[col].std()

        normal_mean = normal_df[col].mean()
        normal_std = normal_df[col].std()

        print(f"\n指标：{col}")
        print(f"全量数据 mean={all_mean:.4f}, std={all_std:.4f}")
        print(f"正常数据 mean={normal_mean:.4f}, std={normal_std:.4f}")
        print("如果异常值把 std 撑大，后续异常的 z-score 会变小，可能导致漏报。")


def save_outputs(df: pd.DataFrame) -> None:
    df.to_csv(SCORE_OUTPUT_PATH, index=False)

    anomaly_df = df[df["zscore_pred_anomaly"] == 1]
    anomaly_df.to_csv(ANOMALY_OUTPUT_PATH, index=False)

    print(f"\n已保存带 Z-score 的完整数据：{SCORE_OUTPUT_PATH}")
    print(f"已保存 Z-score 检测出的异常数据：{ANOMALY_OUTPUT_PATH}")
    print(f"检测出的异常行数：{len(anomaly_df)}")


def print_review_notes(result: dict) -> None:
    print("\n五、检测结果评估")
    print("TP 真正例：", result["TP"])
    print("FP 假正例 / 误报：", result["FP"])
    print("FN 假负例 / 漏报：", result["FN"])
    print("TN 真负例：", result["TN"])
    print("Precision：", result["precision"])
    print("Recall：", result["recall"])
    print("F1：", result["f1"])

    print("\n六、第 23 天复盘")
    print("1. Z-score 可以把不同单位、不同量级的指标放到同一把尺子上。")
    print("2. Z-score 的含义是：当前值偏离均值多少个标准差。")
    print("3. 工程上常用 threshold=3，对应 3-Sigma 经验法则。")
    print("4. threshold 越低，检测越敏感，但误报可能增加。")
    print("5. threshold 越高，检测越保守，但漏报可能增加。")
    print("6. Z-score 依赖均值和标准差，因此容易被极端异常值影响。")
    print("7. Latency 这类长尾分布指标，不一定适合直接使用全局 Z-score。")


if __name__ == "__main__":
    metrics_df = load_metrics()

    metrics_df = add_zscore_columns(metrics_df)
    metrics_df = detect_by_zscore(metrics_df, threshold=3.0)

    compare_thresholds(metrics_df)

    result = evaluate_detection(metrics_df)

    print_top_anomalies(metrics_df)
    print_metric_distribution(metrics_df)
    demonstrate_outlier_masking(metrics_df)

    save_outputs(metrics_df)
    print_review_notes(result)
