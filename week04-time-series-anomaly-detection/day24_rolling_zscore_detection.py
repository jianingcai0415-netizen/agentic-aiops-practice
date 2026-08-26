import pandas as pd

INPUT_PATH = "metrics_7d_with_anomalies.csv"

SCORE_OUTPUT_PATH = "rolling_zscore_metrics_with_scores.csv"
ANOMALY_OUTPUT_PATH = "rolling_zscore_detected_anomalies.csv"
COMPARISON_OUTPUT_PATH = "rolling_window_comparison.csv"

NUMERIC_COLUMNS = ["cpu", "memory", "qps", "latency", "error_rate"]

DEFAULT_WINDOW = 30
THRESHOLD = 3.0


def load_metrics(file_path: str = INPUT_PATH) -> pd.DataFrame:
    df = pd.read_csv(file_path)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    return df


def add_global_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """
    第 23 天方法：全局 Z-score。

    使用整份数据的 mean 和 std 作为静态基线。
    这个方法简单，但无法适应日周期、早晚高峰和趋势变化。
    """

    for col in NUMERIC_COLUMNS:
        mean_value = df[col].mean()
        std_value = df[col].std()

        if std_value == 0:
            df[f"{col}_global_zscore"] = 0
        else:
            df[f"{col}_global_zscore"] = (df[col] - mean_value) / std_value

    return df


def add_rolling_zscore(
    df: pd.DataFrame,
    window: int = DEFAULT_WINDOW,
) -> pd.DataFrame:
    """
    第 24 天方法：Rolling Z-score。

    公式：

        z_t = (x_t - rolling_mean) / rolling_std

    注意：
    这里使用 shift(1)，表示只用“当前时刻之前”的窗口计算基线。

    为什么要 shift(1)？
    因为真实监控系统在判断当前点是否异常时，
    只能参考过去数据，不能把当前点自己也放进基线里。
    否则异常点会污染自己的均值和标准差。
    """

    for col in NUMERIC_COLUMNS:
        past_series = df[col].shift(1)  # 整列数据整体向下移动一行（索引不变，值下移）

        rolling_mean = past_series.rolling(
            window=window,
            min_periods=max(5, window // 3),
        ).mean()

        rolling_std = past_series.rolling(
            window=window,
            min_periods=max(5, window // 3),
        ).std()

        mean_col = f"{col}_rolling_mean_{window}"
        std_col = f"{col}_rolling_std_{window}"
        z_col = f"{col}_rolling_zscore_{window}"

        df[mean_col] = rolling_mean
        df[std_col] = rolling_std

        df[z_col] = (df[col] - df[mean_col]) / df[std_col]

        # 前几行窗口不足，或者 std 为 0 时，z-score 会是 NaN / inf
        df[z_col] = df[z_col].replace([float("inf"), float("-inf")], 0)
        df[z_col] = df[z_col].fillna(0)

    return df


def detect_by_rolling_zscore(
    df: pd.DataFrame,
    window: int = DEFAULT_WINDOW,
    threshold: float = THRESHOLD,
) -> pd.DataFrame:
    flag_columns = []

    for col in NUMERIC_COLUMNS:
        z_col = f"{col}_rolling_zscore_{window}"
        flag_col = f"{col}_rolling_anomaly_{window}"

        df[flag_col] = df[z_col].abs() > threshold
        flag_columns.append(flag_col)

    pred_col = f"rolling_pred_anomaly_{window}"

    df[pred_col] = df[flag_columns].any(axis=1).astype(int)

    return df


def detect_by_global_zscore(
    df: pd.DataFrame,
    threshold: float = THRESHOLD,
) -> pd.DataFrame:
    flag_columns = []

    for col in NUMERIC_COLUMNS:
        z_col = f"{col}_global_zscore"
        flag_col = f"{col}_global_anomaly"

        df[flag_col] = df[z_col].abs() > threshold
        flag_columns.append(flag_col)

    df["global_pred_anomaly"] = df[flag_columns].any(axis=1).astype(int)

    return df


def evaluate_detection(
    df: pd.DataFrame,
    pred_col: str,
) -> dict:
    y_true = df["is_anomaly"]
    y_pred = df[pred_col]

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


def compare_global_and_rolling(df: pd.DataFrame) -> None:
    print("\n一、全局 Z-score vs Rolling Z-score")

    global_result = evaluate_detection(df, "global_pred_anomaly")
    rolling_result = evaluate_detection(df, f"rolling_pred_anomaly_{DEFAULT_WINDOW}")

    print("\n全局 Z-score：")
    print(global_result)

    print(f"\nRolling Z-score，window={DEFAULT_WINDOW}：")
    print(rolling_result)

    print("\n解释：")
    print("全局 Z-score 使用整份数据的均值和标准差，属于静态基线。")
    print("Rolling Z-score 使用过去 N 分钟的均值和标准差，属于动态基线。")
    print("动态基线更适合处理日周期、早晚高峰和短期趋势变化。")


def compare_window_sizes(
    df: pd.DataFrame,
    windows: list[int] | None = None,
    threshold: float = THRESHOLD,
) -> pd.DataFrame:
    if windows is None:
        windows = [5, 15, 30, 60, 180]

    rows = []

    print("\n二、不同窗口大小效果对比")

    for window in windows:
        temp_df = df.copy()

        temp_df = add_rolling_zscore(temp_df, window=window)
        temp_df = detect_by_rolling_zscore(
            temp_df,
            window=window,
            threshold=threshold,
        )

        pred_col = f"rolling_pred_anomaly_{window}"
        result = evaluate_detection(temp_df, pred_col)

        row = {
            "window": window,
            "threshold": threshold,
            **result,  # **result（字典解包）：把 result 字典里的所有键值对“展开”并合并到 row 字典中
        }
        rows.append(row)

        print(
            f"window={window} | "
            f"precision={result['precision']} | "
            f"recall={result['recall']} | "
            f"f1={result['f1']} | "
            f"TP={result['TP']} FP={result['FP']} FN={result['FN']} TN={result['TN']}"
        )

    comparison_df = pd.DataFrame(rows)
    comparison_df.to_csv(COMPARISON_OUTPUT_PATH, index=False)

    print(f"\n窗口对比结果已保存到：{COMPARISON_OUTPUT_PATH}")

    return comparison_df


def show_top_rolling_anomalies(
    df: pd.DataFrame,
    window: int = DEFAULT_WINDOW,
    top_n: int = 15,
) -> None:
    zscore_columns = [f"{col}_rolling_zscore_{window}" for col in NUMERIC_COLUMNS]

    df[f"max_abs_rolling_zscore_{window}"] = df[zscore_columns].abs().max(axis=1)

    top_df = df.sort_values(
        f"max_abs_rolling_zscore_{window}",
        ascending=False,  # ascending意为升序
    ).head(top_n)

    display_columns = [
        "timestamp",
        "cpu",
        "memory",
        "qps",
        "latency",
        "error_rate",
        f"max_abs_rolling_zscore_{window}",
        "is_anomaly",
        f"rolling_pred_anomaly_{window}",
        "anomaly_type",
        "anomaly_scope",
    ]

    print(f"\n三、Rolling Z-score 最高的前 {top_n} 行")
    print(top_df[display_columns])


def analyze_by_anomaly_type(
    df: pd.DataFrame,
    pred_col: str,
) -> None:
    print("\n四、按异常类型观察检测效果")

    anomaly_df = df[df["is_anomaly"] == 1]

    summary = (
        anomaly_df.groupby("anomaly_type")
        .agg(  # 在 Pandas 的 .agg() 方法中，写成 新列名 = ( 现存列名, 聚合函数 )
            total=("timestamp", "count"),
            detected=(pred_col, "sum"),
        )
        .reset_index()
    )

    summary["recall_by_type"] = (summary["detected"] / summary["total"]).round(4)

    print(summary)

    print("\n解释：")
    print("点异常通常更容易被 Rolling Z-score 抓到。")
    print("持续时间很长的区间异常可能会逐渐被窗口吸收，导致后半段漏报。")
    print("关联性异常不一定能被单指标 Z-score 抓到，需要多指标规则或 Agent 推理。")


def show_agentic_multi_window_context(df: pd.DataFrame) -> None:
    """
    演示 Agentic AIOps 中的多窗口思路。

    同时计算短窗口、中窗口、长窗口：
    - 5 分钟：捕捉瞬时突刺
    - 30 分钟：捕捉短期异常
    - 180 分钟：观察长期趋势
    """

    windows = [5, 30, 180]
    temp_df = df.copy()

    for window in windows:
        temp_df = add_rolling_zscore(temp_df, window=window)

    target_index = temp_df[f"cpu_rolling_zscore_5"].abs().idxmax()
    row = temp_df.loc[target_index]

    print("\n五、Agentic AIOps 多窗口上下文示例")
    print(f"时间：{row['timestamp']}")
    print(f"CPU 当前值：{row['cpu']:.2f}")
    print(f"QPS 当前值：{row['qps']:.2f}")
    print(f"Latency 当前值：{row['latency']:.2f}")

    for window in windows:
        print(
            f"{window} 分钟窗口 CPU rolling z-score："
            f"{row[f'cpu_rolling_zscore_{window}']:.4f}"
        )

    print("\n可用于 Agent 的解释：")
    print("短窗口 z-score 很高，说明当前点相对最近几分钟发生突变。")
    print("长窗口 z-score 如果不高，说明它可能只是短时毛刺。")
    print("如果短、中、长窗口 z-score 都很高，说明异常可能已经持续并扩大。")


def save_outputs(
    df: pd.DataFrame,
    window: int = DEFAULT_WINDOW,
) -> None:
    df.to_csv(SCORE_OUTPUT_PATH, index=False)

    pred_col = f"rolling_pred_anomaly_{window}"
    anomaly_df = df[df[pred_col] == 1]
    anomaly_df.to_csv(ANOMALY_OUTPUT_PATH, index=False)

    print(f"\n完整 Rolling Z-score 数据已保存到：{SCORE_OUTPUT_PATH}")
    print(f"检测出的异常数据已保存到：{ANOMALY_OUTPUT_PATH}")
    print(f"检测出的异常行数：{len(anomaly_df)}")


def print_review_notes() -> None:
    print("\n六、第 24 天复盘")
    print("1. 全局 Z-score 使用静态基线，容易被日周期和趋势变化误导。")
    print("2. Rolling Z-score 使用过去 N 分钟作为动态基线，更适合时间序列。")
    print("3. window 太小会过度敏感，也容易被持续异常快速污染。")
    print("4. window 太大会反应迟钝，甚至退化成全局 Z-score。")
    print("5. 实际 AIOps 系统常常会同时计算多个窗口，让 Agent 综合判断。")
    print("6. 单指标 Rolling Z-score 仍然无法完全识别关联性异常。")


if __name__ == "__main__":
    metrics_df = load_metrics()

    metrics_df = add_global_zscore(metrics_df)
    metrics_df = detect_by_global_zscore(metrics_df, threshold=THRESHOLD)

    metrics_df = add_rolling_zscore(metrics_df, window=DEFAULT_WINDOW)
    metrics_df = detect_by_rolling_zscore(
        metrics_df,
        window=DEFAULT_WINDOW,
        threshold=THRESHOLD,
    )

    compare_global_and_rolling(metrics_df)

    compare_window_sizes(metrics_df)

    show_top_rolling_anomalies(metrics_df, window=DEFAULT_WINDOW)

    analyze_by_anomaly_type(
        metrics_df,
        pred_col=f"rolling_pred_anomaly_{DEFAULT_WINDOW}",
    )

    show_agentic_multi_window_context(metrics_df)

    save_outputs(metrics_df, window=DEFAULT_WINDOW)

    print_review_notes()
