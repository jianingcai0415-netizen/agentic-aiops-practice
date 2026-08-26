import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

ZSCORE_PATH = "zscore_metrics_with_scores.csv"
ROLLING_PATH = "rolling_zscore_metrics_with_scores.csv"
IFOREST_PATH = "iforest_metrics_with_scores.csv"

COMPARISON_CSV = "algorithm_comparison.csv"
COMPARISON_MD = "algorithm_comparison.md"
RECALL_BY_TYPE_CSV = "algorithm_recall_by_type.csv"


def load_algorithm_outputs() -> dict[str, pd.DataFrame]:
    zscore_df = pd.read_csv(ZSCORE_PATH)
    rolling_df = pd.read_csv(ROLLING_PATH)
    iforest_df = pd.read_csv(IFOREST_PATH)

    return {
        "global_zscore": zscore_df,
        "rolling_zscore": rolling_df,
        "isolation_forest": iforest_df,
    }


def find_rolling_pred_column(df: pd.DataFrame) -> str:
    """
    Rolling Z-score 的预测列可能叫：
    rolling_pred_anomaly_30
    rolling_pred_anomaly_60
    等。

    这里自动寻找第一个 rolling_pred_anomaly 开头的列。
    """

    for col in df.columns:
        if col.startswith("rolling_pred_anomaly"):
            return col

    raise ValueError("没有找到 rolling_pred_anomaly 开头的预测列")
    # raise：Python 的关键字（Keyword），专门用来主动抛出异常
    # ValueError：Python 内置的异常类型，直译是“值错误”;("...")：自定义的报错信息


def get_prediction_column(algorithm_name: str, df: pd.DataFrame) -> str:
    if algorithm_name == "global_zscore":
        return "zscore_pred_anomaly"

    if algorithm_name == "rolling_zscore":
        return find_rolling_pred_column(df)

    if algorithm_name == "isolation_forest":
        return "iforest_pred_anomaly"

    raise ValueError(f"未知算法：{algorithm_name}")


def evaluate_algorithm(
    algorithm_name: str,
    y_true: pd.Series,
    y_pred: pd.Series,
) -> dict:
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    alarm_count = int(y_pred.sum())
    true_anomaly_count = int(y_true.sum())
    total_count = len(y_true)

    return {
        "algorithm": algorithm_name,
        "total": total_count,
        "true_anomalies": true_anomaly_count,
        "alarm_count": alarm_count,
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def build_comparison_table(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []

    for algorithm_name, df in outputs.items():
        pred_col = get_prediction_column(algorithm_name, df)

        y_true = df["is_anomaly"]
        y_pred = df[pred_col]

        result = evaluate_algorithm(algorithm_name, y_true, y_pred)
        rows.append(result)

    # 增加一个“永远预测正常”的弱智基线，用来说明 accuracy 陷阱
    first_df = next(
        iter(outputs.values())
    )  # iter(outputs.values()) 把字典里的所有 DataFrame 变成一个迭代器;next(...) 取出第一个 DataFrame
    y_true = first_df["is_anomaly"]
    y_pred_all_normal = pd.Series([0] * len(y_true))

    dummy_result = evaluate_algorithm(
        "dummy_all_normal",
        y_true,
        y_pred_all_normal,
    )
    rows.append(dummy_result)

    comparison_df = pd.DataFrame(rows)

    return comparison_df


def build_recall_by_type(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []

    for algorithm_name, df in outputs.items():
        pred_col = get_prediction_column(algorithm_name, df)

        anomaly_df = df[df["is_anomaly"] == 1]

        grouped = (
            anomaly_df.groupby("anomaly_type")
            .agg(
                total=("timestamp", "count"),
                detected=(pred_col, "sum"),
            )
            .reset_index()
        )

        grouped["algorithm"] = algorithm_name
        grouped["recall_by_type"] = (grouped["detected"] / grouped["total"]).round(4)

        rows.append(grouped)

    recall_by_type_df = pd.concat(rows, ignore_index=True)
    # 多个 DataFrame 按行（上下堆叠）或列（左右拼接）合并成一个新的 DataFrame；ignore_index=True：强制丢弃所有原始行号，重头开始编号

    recall_by_type_df = recall_by_type_df[
        [
            "algorithm",
            "anomaly_type",
            "total",
            "detected",
            "recall_by_type",
        ]
    ]

    return recall_by_type_df


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    """
    优先使用 pandas 的 to_markdown。
    如果你的环境没有 tabulate，就用简易 Markdown 表格兜底。
    """

    try:
        return df.to_markdown(index=False)
    except ImportError:
        headers = list(df.columns)
        lines = []

        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")

        for _, row in df.iterrows():
            values = [str(row[col]) for col in headers]
            lines.append("| " + " | ".join(values) + " |")

        return "\n".join(lines)


def save_reports(
    comparison_df: pd.DataFrame,
    recall_by_type_df: pd.DataFrame,
) -> None:
    comparison_df.to_csv(COMPARISON_CSV, index=False)
    recall_by_type_df.to_csv(RECALL_BY_TYPE_CSV, index=False)

    markdown = "# 第 26 天：异常检测算法效果对比\n\n"

    markdown += "## 总体指标对比\n\n"
    markdown += dataframe_to_markdown(comparison_df)
    markdown += "\n\n"

    markdown += "## 按异常类型的召回率\n\n"
    markdown += dataframe_to_markdown(recall_by_type_df)
    markdown += "\n\n"

    markdown += "## 结论摘要\n\n"
    markdown += "- Accuracy 在 AIOps 异常检测中不可靠，因为正常样本远多于异常样本。\n"
    markdown += "- Precision 反映误报控制能力。\n"
    markdown += "- Recall 反映漏报控制能力。\n"
    markdown += "- F1 综合平衡 Precision 和 Recall。\n"
    markdown += "- 全局 Z-score 简单透明，但容易被周期性和趋势误导。\n"
    markdown += "- Rolling Z-score 使用动态基线，更适合单指标时间序列异常。\n"
    markdown += "- Isolation Forest 能处理多指标组合异常，但解释性弱于 Z-score。\n"

    with open(COMPARISON_MD, "w", encoding="utf-8") as f:
        f.write(markdown)

    print(f"\n已保存：{COMPARISON_CSV}")
    print(f"已保存：{RECALL_BY_TYPE_CSV}")
    print(f"已保存：{COMPARISON_MD}")


def print_accuracy_trap(comparison_df: pd.DataFrame) -> None:
    dummy = comparison_df[comparison_df["algorithm"] == "dummy_all_normal"].iloc[0]

    print("\n一、Accuracy 陷阱演示")
    print("dummy_all_normal 表示永远预测系统正常，永远不报警。")
    print("它的 accuracy:", dummy["accuracy"])
    print("它的 recall:", dummy["recall"])

    print("\n解释：")
    print("如果正常样本占绝大多数，永远预测正常也能获得很高 accuracy。")
    print("但它抓不到任何真实异常，recall = 0。")
    print("所以 AIOps 异常检测不能只看 accuracy。")


def print_comparison_explanation(comparison_df: pd.DataFrame) -> None:
    print("\n二、总体指标对比")
    print(comparison_df)

    print("\n三、算法体感解释")

    print("\n1. global_zscore")
    print("优点：简单、透明、容易解释。")
    print("缺点：使用全局静态基线，容易误报早晚高峰，也可能漏掉慢性异常。")

    print("\n2. rolling_zscore")
    print("优点：使用动态基线，更适合时间序列趋势和周期变化。")
    print("缺点：本质上仍是单指标检测，难以理解多指标组合异常。")

    print("\n3. isolation_forest")
    print("优点：能在多维空间中发现罕见组合，适合多指标异常检测。")
    print("缺点：偏黑盒，解释性不如 Z-score。")

    print("\n4. dummy_all_normal")
    print("用途：演示 accuracy 为什么会骗人。")
    print("它不会产生误报，但会漏掉所有异常。")


def print_agentic_tool_guide() -> None:
    print("\n四、Agentic AIOps 兵器谱")

    print("\ntool_global_zscore")
    print("适用：快速检查某个指标是否明显偏离长期均值。")
    print("优点：快、简单、可解释。")
    print("风险：不适合周期性强的指标。")

    print("\ntool_rolling_zscore")
    print("适用：检查单个指标相对最近窗口是否突变。")
    print("优点：适合 CPU、Latency 等时间序列趋势异常。")
    print("风险：窗口大小需要调参，持续异常可能污染基线。")

    print("\ntool_isolation_forest")
    print("适用：检查 CPU、QPS、Latency、Error Rate 的多维组合是否罕见。")
    print("优点：适合发现上下文异常和组合异常。")
    print("风险：解释性较弱，需要结合日志、指标和链路工具二次确认。")


def print_interview_summary() -> None:
    print("\n五、第 26 天面试表达总结")
    print(
        "我用第 22 天人工注入的异常标签作为 ground truth，"
        "分别评估了全局 Z-score、Rolling Z-score 和 Isolation Forest。"
    )
    print(
        "评估时我没有只看 accuracy，因为 AIOps 异常检测是典型的类别不平衡问题，"
        "正常样本远多于异常样本，永远预测正常也可能得到很高准确率。"
    )
    print(
        "因此我重点关注 Precision、Recall 和 F1。"
        "Precision 反映误报控制能力，Recall 反映漏报控制能力，F1 用于综合权衡。"
    )
    print(
        "从算法特点看，全局 Z-score 简单但容易被周期性误导；"
        "Rolling Z-score 使用动态基线，更适合单指标时间序列异常；"
        "Isolation Forest 能处理多指标组合异常，更适合复杂 AIOps 场景，"
        "但解释性弱，需要结合 Agent 的工具调用进行二次分析。"
    )


if __name__ == "__main__":
    outputs = load_algorithm_outputs()

    comparison_df = build_comparison_table(outputs)
    recall_by_type_df = build_recall_by_type(outputs)

    print_accuracy_trap(comparison_df)
    print_comparison_explanation(comparison_df)

    print("\n四、按异常类型召回率")
    print(recall_by_type_df)

    print_agentic_tool_guide()
    print_interview_summary()

    save_reports(comparison_df, recall_by_type_df)
