import argparse

import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score

from detector import (
    build_detection_result,
    detect_by_isolation_forest,
    detect_by_rolling_zscore,
    detect_by_zscore,
)

DEFAULT_INPUT = "metrics_7d_with_anomalies.csv"
DEFAULT_OUTPUT = "detector_result.csv"

FEATURE_COLUMNS = [
    "cpu",
    "memory",
    "qps",
    "latency",
    "error_rate",
]


def load_metrics(file_path: str) -> pd.DataFrame:
    df = pd.read_csv(file_path)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    # 丢弃（drop=True）：把原来那些乱七八糟的索引标签（0, 1, 2... 或时间戳）彻底扔掉，不再作为新列保留。
    return df


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    给 Isolation Forest 补充时间上下文。

    注意：
    这是主程序的数据准备逻辑，
    不放进 detector.py。
    """

    df = df.copy()

    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    return df


def add_context_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    给 Isolation Forest 补充简单交叉特征。

    这些属于特征工程，不属于 detector.py 的核心算法。
    """

    df = df.copy()
    small_value = 1e-6

    df["cpu_per_qps"] = df["cpu"] / (df["qps"] + small_value)
    df["latency_per_qps"] = df["latency"] / (df["qps"] + small_value)
    df["error_per_qps"] = df["error_rate"] / (df["qps"] + small_value)

    return df


def prepare_iforest_features(df: pd.DataFrame) -> pd.DataFrame:
    df = add_time_features(df)
    df = add_context_features(df)

    feature_columns = FEATURE_COLUMNS + [
        "hour",
        "day_of_week",
        "cpu_per_qps",
        "latency_per_qps",
        "error_per_qps",
    ]

    return df[feature_columns]


def evaluate_if_possible(df: pd.DataFrame, pred_col: str) -> None:
    """
    如果数据里有 is_anomaly，就计算 Precision / Recall / F1。
    如果没有，就只跳过评估。

    这样设计是为了兼容未来 Prometheus 实时数据。
    线上实时数据通常没有 ground truth 标签。
    """

    if "is_anomaly" not in df.columns:
        print("当前数据没有 is_anomaly，跳过评估。")
        return

    y_true = df["is_anomaly"]
    y_pred = df[pred_col]

    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    print("\n评估结果：")
    print("Precision:", round(precision, 4))
    print("Recall:", round(recall, 4))
    print("F1:", round(f1, 4))


def run_zscore(df: pd.DataFrame, metric: str, threshold: float) -> pd.DataFrame:
    labels = detect_by_zscore(
        data=df[metric],
        threshold=threshold,
    )

    result_df = build_detection_result(
        df=df,
        labels=labels,
        pred_col="zscore_pred_anomaly",
    )

    return result_df


def run_rolling_zscore(
    df: pd.DataFrame,
    metric: str,
    window_size: int,
    threshold: float,
) -> pd.DataFrame:
    labels = detect_by_rolling_zscore(
        data=df[metric],
        window_size=window_size,
        threshold=threshold,
    )

    result_df = build_detection_result(
        df=df,
        labels=labels,
        pred_col="rolling_zscore_pred_anomaly",
    )

    return result_df


def run_isolation_forest(
    df: pd.DataFrame,
    contamination: float | str,
) -> pd.DataFrame:
    features = prepare_iforest_features(df)

    labels, scores = detect_by_isolation_forest(
        features=features,
        contamination=contamination,
        n_estimators=100,
        random_state=42,
    )

    result_df = build_detection_result(
        df=df,
        labels=labels,
        scores=scores,
        pred_col="iforest_pred_anomaly",
        score_col="iforest_anomaly_score",
    )

    return result_df


def parse_contamination(value: str) -> float | str:
    if value == "auto":
        return "auto"

    return float(value)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(  # argparse.ArgumentParser(...)：创建一个“参数解析器”对象
        description="Run anomaly detector with selected algorithm.",
    )

    parser.add_argument(
        "--input",
        default=DEFAULT_INPUT,
        help="Input metrics CSV file.",
    )

    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help="Output result CSV file.",
    )

    parser.add_argument(
        "--algorithm",
        choices=["zscore", "rolling_zscore", "isolation_forest"],
        required=True,
        help="Detector algorithm.",
    )

    parser.add_argument(
        "--metric",
        default="cpu",
        help="Single metric used by zscore or rolling_zscore.",
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=3.0,
        help="Z-score threshold.",
    )

    parser.add_argument(
        "--window-size",
        type=int,
        default=30,
        help="Rolling window size.",
    )

    parser.add_argument(
        "--contamination",
        default="auto",
        help='Isolation Forest contamination, for example "auto", 0.01, 0.02.',
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    df = load_metrics(args.input)

    if args.algorithm == "zscore":
        result_df = run_zscore(
            df=df,
            metric=args.metric,
            threshold=args.threshold,
        )
        pred_col = "zscore_pred_anomaly"

    elif args.algorithm == "rolling_zscore":
        result_df = run_rolling_zscore(
            df=df,
            metric=args.metric,
            window_size=args.window_size,
            threshold=args.threshold,
        )
        pred_col = "rolling_zscore_pred_anomaly"

    else:
        contamination = parse_contamination(args.contamination)
        result_df = run_isolation_forest(
            df=df,
            contamination=contamination,
        )
        pred_col = "iforest_pred_anomaly"

    result_df.to_csv(args.output, index=False)

    print(f"算法：{args.algorithm}")
    print(f"输入文件：{args.input}")
    print(f"输出文件：{args.output}")
    print(f"检测出的异常行数：{int(result_df[pred_col].sum())}")

    evaluate_if_possible(result_df, pred_col)


if __name__ == "__main__":
    main()
# 我把异常检测算法封装到了 detector.py 中，算法函数只接收 pandas Series 或 DataFrame，不负责读取 CSV，也不绑定任何数据源。
# 主程序 run_detector.py 负责数据读取、参数解析和算法选择。
# 这样做实现了数据采集和异常检测的关注点分离。
# 如果后续要接 Prometheus，只需要新增 data_fetcher.py，通过 Prometheus HTTP API 拉取指标并转成 DataFrame，再复用 detector.py 里的检测函数即可。
