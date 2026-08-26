import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix

INPUT_PATH = "metrics_7d_with_anomalies.csv"

SCORE_OUTPUT_PATH = "iforest_metrics_with_scores.csv"
ANOMALY_OUTPUT_PATH = "iforest_detected_anomalies.csv"

FEATURE_COLUMNS = [
    "cpu",
    "memory",
    "qps",
    "latency",
    "error_rate",
]


def load_metrics(file_path: str = INPUT_PATH) -> pd.DataFrame:
    df = pd.read_csv(file_path)

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    return df


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    时间本身也是 AIOps 的重要上下文。

    例如：
    - 凌晨 3 点 QPS 低，可能正常
    - 下午 3 点 QPS 低，可能异常

    Isolation Forest 不能直接吃 datetime，
    所以这里提取 hour 和 day_of_week。
    """
    # 下面运行前提：df["timestamp"] 这一列必须是 Pandas 的 datetime64[ns]（时间类型），绝对不能是字符串（str）。
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    return df


def add_context_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    增加一些简单的交叉特征，帮助模型理解多指标关系。

    例如：
    - CPU / QPS：单位流量消耗了多少 CPU
    - Latency / QPS：单位流量对应的延迟压力

    这些特征能帮助识别：
    QPS 不高但 CPU 很高、QPS 下降但错误率升高等关联性异常。
    """

    small_value = 1e-6  # 防止下面qps为0时计算结果无穷大

    df["cpu_per_qps"] = df["cpu"] / (df["qps"] + small_value)
    df["latency_per_qps"] = df["latency"] / (df["qps"] + small_value)
    df["error_per_qps"] = df["error_rate"] / (df["qps"] + small_value)

    return df


def prepare_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """
    Isolation Forest 的输入必须是纯数值矩阵 X。

    不能直接把 timestamp、anomaly_type 这种字符串列喂进去。
    """

    df = add_time_features(df)
    df = add_context_features(df)

    feature_columns = FEATURE_COLUMNS + [
        "hour",
        "day_of_week",
        "cpu_per_qps",
        "latency_per_qps",
        "error_per_qps",
    ]

    X = df[feature_columns].copy()

    for col in feature_columns:
        X[col] = pd.to_numeric(
            X[col], errors="coerce"
        )  # pandas.to_numeric(arg, errors='raise', downcast=None)

    X = X.replace([float("inf"), float("-inf")], pd.NA)
    X = X.fillna(X.median(numeric_only=True))  # numeric_only=True只转数字类型

    return X, feature_columns


def train_isolation_forest(
    X: pd.DataFrame,
    contamination: float = 0.02,
) -> IsolationForest:
    """
    contamination 表示预估异常比例。

    例如：
    0.02 表示认为大约 2% 的数据是异常。

    真实生产里 contamination 很难准确知道，
    可以先从 0.01、0.02、0.05 做对比实验。
    """

    model = IsolationForest(
        n_estimators=100,
        contamination=contamination,
        random_state=42,  # 锁定随机数生成器的“初始种子”
    )

    model.fit(
        X
    )  # fit 阶段只学习数据的“分布形状”，并不生成预测标签,，模型会记录下每棵树的内部结构（切分规则）

    return model


def detect_anomalies(
    df: pd.DataFrame,
    X: pd.DataFrame,
    model: IsolationForest,
) -> pd.DataFrame:
    """
    fit_predict / predict 输出：
    1  = 正常
    -1 = 异常

    decision_function 输出：
    连续异常分数。
    分数越低，越异常。
    """

    raw_pred = model.predict(X)  # 对 X 里的每一行数据进行投票判决0，1
    anomaly_score = model.decision_function(X)

    df["iforest_raw_pred"] = raw_pred
    df["iforest_anomaly_score"] = anomaly_score

    df["iforest_pred_anomaly"] = (df["iforest_raw_pred"] == -1).astype(
        int
    )  # 将True和False转换成0，1这样的

    return df


def evaluate_detection(df: pd.DataFrame) -> dict:
    y_true = df["is_anomaly"]
    y_pred = df["iforest_pred_anomaly"]

    precision = precision_score(
        y_true, y_pred, zero_division=0
    )  # zero_division=0：当分母为 0 时，直接返回 0 分
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    tn, fp, fn, tp = confusion_matrix(
        y_true, y_pred
    ).ravel()  # 把 confusion_matrix 射出来的 2x2 矩阵输出成一维矩阵且顺序固定

    return {
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def compare_contamination_values(df: pd.DataFrame, X: pd.DataFrame) -> None:
    print("\n一、不同 contamination 参数效果对比")

    contamination_values = [0.005, 0.01, 0.02, 0.05]

    for contamination in contamination_values:
        model = train_isolation_forest(X, contamination=contamination)

        temp_df = df.copy()
        temp_df = detect_anomalies(temp_df, X, model)

        result = evaluate_detection(temp_df)

        print(
            f"contamination={contamination} | "
            f"precision={result['precision']} | "
            f"recall={result['recall']} | "
            f"f1={result['f1']} | "
            f"TP={result['TP']} FP={result['FP']} FN={result['FN']} TN={result['TN']}"
        )


def show_top_anomalies(df: pd.DataFrame, top_n: int = 15) -> None:
    """
    Isolation Forest 的 decision_function 分数越低，越异常。
    """

    top_df = df.sort_values("iforest_anomaly_score", ascending=True).head(
        top_n
    )  # sort_values() 的 ascending 参数默认值为 True

    display_columns = [
        "timestamp",
        "cpu",
        "memory",
        "qps",
        "latency",
        "error_rate",
        "iforest_anomaly_score",
        "is_anomaly",
        "iforest_pred_anomaly",
        "anomaly_type",
        "anomaly_scope",
    ]

    print(f"\n二、Isolation Forest 判定最异常的前 {top_n} 行")
    print(top_df[display_columns])


def analyze_by_anomaly_type(df: pd.DataFrame) -> None:
    print("\n三、按异常类型观察检测效果")

    anomaly_df = df[df["is_anomaly"] == 1]

    summary = (
        anomaly_df.groupby("anomaly_type")
        .agg(
            total=("timestamp", "count"),
            detected=("iforest_pred_anomaly", "sum"),
            avg_score=("iforest_anomaly_score", "mean"),
        )
        .reset_index()
    )

    summary["recall_by_type"] = (summary["detected"] / summary["total"]).round(4)

    print(summary)

    print("\n解释：")
    print("Isolation Forest 对多指标组合异常更敏感。")
    print(
        "如果某类异常单个指标不极端，但组合关系很罕见，iForest 可能比单指标 Z-score 更容易发现。"
    )


def show_agentic_context(df: pd.DataFrame) -> None:
    """
    展示如何把 Isolation Forest 的结果交给大模型 Agent。
    """

    anomaly_df = df[df["iforest_pred_anomaly"] == 1]

    if anomaly_df.empty:
        print("\n四、Agentic AIOps 上下文示例")
        print("当前没有检测到异常。")
        return

    row = anomaly_df.sort_values("iforest_anomaly_score").iloc[0]

    print("\n四、Agentic AIOps 上下文示例")

    message = f"""
当前时间：{row["timestamp"]}

Isolation Forest 判断：异常
异常分数：{row["iforest_anomaly_score"]:.6f}
分数解释：decision_function 分数越低，越异常。

当前指标：
CPU = {row["cpu"]:.2f}
Memory = {row["memory"]:.2f}
QPS = {row["qps"]:.2f}
Latency = {row["latency"]:.2f}
Error Rate = {row["error_rate"]:.4f}

真实异常标签：
is_anomaly = {row["is_anomaly"]}
anomaly_type = {row["anomaly_type"]}

Agent 推理提示：
该点在多维指标空间中较容易被孤立，说明它的组合形态很少见。
下一步可以调用日志查询、服务依赖查询、下游数据库状态查询等工具进一步确认根因。
"""
    print(message)


def save_outputs(df: pd.DataFrame) -> None:
    df.to_csv(SCORE_OUTPUT_PATH, index=False)

    anomaly_df = df[df["iforest_pred_anomaly"] == 1]
    anomaly_df.to_csv(ANOMALY_OUTPUT_PATH, index=False)

    print(f"\n完整检测结果已保存到：{SCORE_OUTPUT_PATH}")
    print(f"检测出的异常数据已保存到：{ANOMALY_OUTPUT_PATH}")
    print(f"检测出的异常行数：{len(anomaly_df)}")


def print_review_notes(result: dict, feature_columns: list[str]) -> None:
    print("\n五、检测结果评估")
    print("TP 真正例：", result["TP"])
    print("FP 假正例 / 误报：", result["FP"])
    print("FN 假负例 / 漏报：", result["FN"])
    print("TN 真负例：", result["TN"])
    print("Precision：", result["precision"])
    print("Recall：", result["recall"])
    print("F1：", result["f1"])

    print("\n六、使用的特征列")
    for col in feature_columns:
        print("-", col)

    print("\n七、第 25 天复盘")
    print("1. Isolation Forest 不需要标签，属于无监督异常检测方法。")
    print("2. 它的核心思想是：异常点更少、更偏，通常更容易被随机切分孤立。")
    print("3. predict 输出 1 表示正常，-1 表示异常。")
    print("4. decision_function 输出连续异常分数，分数越低越异常。")
    print("5. contamination 表示预估异常比例，会直接影响模型判多少点为异常。")
    print("6. Isolation Forest 适合多指标异常检测，因为它能在多维空间中发现罕见组合。")
    print("7. 它可以减少手写复杂交叉规则，例如 CPU 高但 QPS 低、QPS 低但错误率高等。")


if __name__ == "__main__":
    metrics_df = load_metrics()

    X, used_features = prepare_feature_matrix(metrics_df)

    compare_contamination_values(metrics_df, X)

    iforest_model = train_isolation_forest(X, contamination=0.02)

    metrics_df = detect_anomalies(metrics_df, X, iforest_model)

    result = evaluate_detection(metrics_df)

    show_top_anomalies(metrics_df)
    analyze_by_anomaly_type(metrics_df)
    show_agentic_context(metrics_df)
    save_outputs(metrics_df)
    print_review_notes(result, used_features)
    # 突刺/组合类异常（1分钟内剧烈变化） → 无脑信任 Isolation Forest（全抓）
    # 渐进/漂移类异常（连续几分钟缓慢爬坡） → 彻底放弃 Isolation Forest（半瞎）
