def calculate_confusion_matrix(y_true: list[int], y_pred: list[int]) -> dict:
    tp = 0
    fp = 0
    fn = 0
    tn = 0

    for true_label, pred_label in zip(y_true, y_pred):
        if true_label == 1 and pred_label == 1:
            tp += 1
        elif true_label == 0 and pred_label == 1:
            fp += 1
        elif true_label == 1 and pred_label == 0:
            fn += 1
        elif true_label == 0 and pred_label == 0:
            tn += 1

    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
    }


def precision_recall_f1(y_true: list[int], y_pred: list[int]) -> dict:
    matrix = calculate_confusion_matrix(y_true, y_pred)

    tp = matrix["TP"]
    fp = matrix["FP"]
    fn = matrix["FN"]
    tn = matrix["TN"]

    precision = tp / (tp + fp) if tp + fp != 0 else 0
    recall = tp / (tp + fn) if tp + fn != 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall != 0 else 0

    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def print_case_analysis(y_true: list[int], y_pred: list[int]) -> None:
    print("逐条样本分析：")

    for index, (true_label, pred_label) in enumerate(
        zip(y_true, y_pred)
    ):  # enumerate() 返回的是一个迭代器（Iterator）
        if true_label == 1 and pred_label == 1:
            case_type = "TP 真正例：真实异常，预测异常，成功告警"
        elif true_label == 0 and pred_label == 1:
            case_type = "FP 假正例：真实正常，预测异常，误报"
        elif true_label == 1 and pred_label == 0:
            case_type = "FN 假负例：真实异常，预测正常，漏报"
        else:
            case_type = "TN 真负例：真实正常，预测正常，保持安静"

        print(
            f"样本 {index}: "
            f"真实标签={true_label}, "
            f"预测标签={pred_label}, "
            f"{case_type}"
        )


def print_metric_explanation(result: dict) -> None:
    print("\n混淆矩阵：")
    print("TP 真正例:", result["TP"])
    print("FP 假正例 / 误报:", result["FP"])
    print("FN 假负例 / 漏报:", result["FN"])
    print("TN 真负例:", result["TN"])

    print("\n评估指标：")
    print("Precision 查准率:", result["precision"])
    print("Recall 查全率:", result["recall"])
    print("F1 Score:", result["f1"])

    print("\n公式解释：")
    print("Precision = TP / (TP + FP)")
    print("含义：所有发出的告警中，有多少是真的异常。")
    print("Precision 低，说明误报多。")

    print("\nRecall = TP / (TP + FN)")
    print("含义：所有真实异常中，有多少被模型抓到了。")
    print("Recall 低，说明漏报多。")

    print("\nF1 = 2 * Precision * Recall / (Precision + Recall)")
    print("含义：综合平衡查准率和查全率。")


def print_aiops_review() -> None:
    print("\nAIOps 复盘：误报和漏报哪个更严重？")

    print("\n从绝对后果看：漏报 FN 更严重。")
    print("因为真实故障没有被发现，可能导致业务中断、资损或 P0 事故。")
    print("所以异常检测系统必须有较高 Recall，不能轻易漏掉真实故障。")

    print("\n从工程落地看：误报 FP 是长期可用性的最大障碍。")
    print("因为大量误报会造成告警疲劳，运维人员最终会忽略甚至关闭告警。")
    print("在 Agentic AIOps 中，高误报还可能触发错误的自动化操作。")

    print("\n结论：")
    print("早期系统可以优先保证 Recall，宁可多报。")
    print("成熟系统必须通过告警收敛、去噪和二次推理提升 Precision。")


if __name__ == "__main__":
    # 1 表示真实异常，0 表示真实正常
    y_true = [0, 0, 1, 1, 0, 1, 0, 1, 0, 0]

    # 模拟模型预测结果
    y_pred = [0, 1, 1, 0, 0, 1, 0, 1, 0, 1]

    print_case_analysis(y_true, y_pred)

    result = precision_recall_f1(y_true, y_pred)

    print_metric_explanation(result)

    print_aiops_review()
