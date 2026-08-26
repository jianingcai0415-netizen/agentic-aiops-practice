from typing import Literal

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

PredictionLabel = Literal[1, -1]


def detect_by_zscore(
    data: pd.Series,
    threshold: float = 3.0,
) -> np.ndarray:  # np.ndarray（N维数组）在内存中是一块连续的同类型数据块
    """
    使用全局 Z-score 检测单个指标异常。

    参数：
    data:
        单个指标序列，例如 df["cpu"]。
    threshold:
        Z-score 阈值，默认 3.0。

    返回：
    np.ndarray:
        1 表示正常，-1 表示异常。

    注意：
    这个函数只关心传进来的 Series。
    它不读取 CSV，不保存文件，不打印结果。
    """

    mean_value = data.mean()
    std_value = data.std()

    if std_value == 0 or pd.isna(std_value):
        return np.ones(len(data), dtype=int)
    # np.ones(shape, dtype=float, order='C')，就是纯填1，最后一个参数指定风格，C风格行主序，F风格列主序

    zscore = (data - mean_value) / std_value

    labels = np.where(
        zscore.abs() > threshold, -1, 1
    )  # np.where(条件, 值_if_True, 值_if_False)

    return labels


def detect_by_rolling_zscore(
    data: pd.Series,
    window_size: int = 30,
    threshold: float = 3.0,
    min_periods: int | None = None,
) -> np.ndarray:
    """
    使用 Rolling Z-score 检测单个指标异常。

    参数：
    data:
        单个指标序列，例如 df["latency"]。
    window_size:
        滑动窗口大小，例如 30 表示过去 30 个点。
    threshold:
        Z-score 阈值。
    min_periods:
        最少需要多少个历史点才开始计算 rolling 统计量。

    返回：
    np.ndarray:
        1 表示正常，-1 表示异常。

    重要设计：
    使用 shift(1)，只使用当前点之前的数据作为基线。
    """

    if min_periods is None:
        min_periods = max(5, window_size // 3)

    past_data = data.shift(1)

    rolling_mean = past_data.rolling(
        window=window_size,
        min_periods=min_periods,
    ).mean()

    rolling_std = past_data.rolling(
        window=window_size,
        min_periods=min_periods,
    ).std()

    rolling_zscore = (data - rolling_mean) / rolling_std

    rolling_zscore = rolling_zscore.replace(
        [float("inf"), float("-inf")],
        0,
    )
    rolling_zscore = rolling_zscore.fillna(0)

    labels = np.where(rolling_zscore.abs() > threshold, -1, 1)

    return labels


def detect_by_isolation_forest(
    features: pd.DataFrame,
    contamination: float | str = "auto",
    n_estimators: int = 100,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """
    使用 Isolation Forest 检测多指标异常。

    参数：
    features:
        多列数值特征矩阵，例如：
        df[["cpu", "memory", "qps", "latency", "error_rate"]]
    contamination:
        预估异常比例。
        可以是 "auto"，也可以是 0.01、0.02 等浮点数。
    n_estimators:
        森林中树的数量。
    random_state:
        随机种子，保证结果可复现。

    返回：
    tuple[np.ndarray, np.ndarray]:
        labels:
            1 表示正常，-1 表示异常。
        scores:
            decision_function 输出的连续异常分数。
            分数越低，越异常。

    注意：
    这个函数不关心数据来自 CSV、Prometheus 还是数据库。
    它只接收已经准备好的数值特征 DataFrame。
    """

    clean_features = features.copy()

    for col in clean_features.columns:
        clean_features[col] = pd.to_numeric(clean_features[col], errors="coerce")

    clean_features = clean_features.replace(
        [float("inf"), float("-inf")],
        pd.NA,
    )
    clean_features = clean_features.fillna(clean_features.median(numeric_only=True))
    # numeric_only=True：只对数字列（int、float）计算中位数，跳过非数字列（比如 timestamp 字符串）
    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=random_state,
    )

    labels = model.fit_predict(
        clean_features
    )  # fit（训练）；predict（预测），输出1和-1
    scores = model.decision_function(clean_features)  # 计算连续分数

    return labels, scores


def labels_to_binary(labels: np.ndarray) -> np.ndarray:
    """
    把算法统一输出的 1 / -1 转成 0 / 1。

    输入：
    1  = 正常
    -1 = 异常

    输出：
    0 = 正常
    1 = 异常

    这样更方便和 is_anomaly 真实标签计算 Precision / Recall / F1。
    """

    return np.where(labels == -1, 1, 0)


def build_detection_result(
    df: pd.DataFrame,
    labels: np.ndarray,
    scores: np.ndarray | None = None,
    pred_col: str = "pred_anomaly",
    score_col: str = "anomaly_score",
) -> pd.DataFrame:
    """
    把检测结果合并回原始 DataFrame。

    参数：
    df:
        原始数据。
    labels:
        1 / -1 格式的检测结果。
    scores:
        连续异常分数，可选。
    pred_col:
        输出的异常预测列名。
    score_col:
        输出的异常分数列名。

    返回：
    pd.DataFrame:
        带检测结果的新 DataFrame。
    """

    result_df = df.copy()

    result_df["raw_label"] = labels
    result_df[pred_col] = labels_to_binary(labels)

    if scores is not None:
        result_df[score_col] = scores

    return result_df
