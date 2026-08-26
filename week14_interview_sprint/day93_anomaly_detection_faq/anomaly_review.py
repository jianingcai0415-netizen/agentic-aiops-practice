"""Day93：固定样本复现全局 Z-score、Rolling Z-score 与 Isolation Forest。"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

from sklearn.ensemble import IsolationForest

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from interview_tools.anomaly_evaluation import evaluate_binary_predictions


def build_demo_series() -> list[dict[str, float | int]]:
    """构造正常潮汐、一次已知冷启动毛刺和三处真实异常。"""
    rows: list[dict[str, float | int]] = []
    for index in range(40):
        cpu = 35.0 + (index % 8) * 1.3
        latency = 0.10 + (index % 5) * 0.01
        qps = 120.0 + (index % 6) * 4.0
        label = 0
        if index == 2:
            # 已知冷启动造成短暂延迟，但未影响业务，不计为真实故障。
            latency = 3.2
        if index in {12, 24, 36}:
            cpu, latency, qps, label = 92.0, 3.2, 0.0, 1
        rows.append({"index": index, "cpu": cpu, "latency": latency, "qps": qps, "label": label})
    return rows


def _binary_metrics(labels: list[int], predictions: list[int]) -> dict[str, float | int]:
    result = evaluate_binary_predictions(labels, predictions)
    matrix = result.pop("confusion_matrix")
    result.update(matrix)
    return result


def _global_zscore(values: list[float], threshold: float = 2.5) -> list[int]:
    baseline, deviation = mean(values), pstdev(values)
    return [int(deviation > 0 and abs(value - baseline) / deviation > threshold) for value in values]


def _rolling_zscore(values: list[float], window: int, threshold: float = 2.5) -> list[int]:
    predictions: list[int] = []
    for index, value in enumerate(values):
        history = values[max(0, index - window) : index]
        if len(history) < window:
            predictions.append(0)
            continue
        deviation = pstdev(history)
        score = math.inf if deviation == 0 and value != mean(history) else (abs(value - mean(history)) / deviation if deviation else 0.0)
        predictions.append(int(score > threshold))
    return predictions


def compare_detectors(rows: list[dict[str, float | int]], rolling_window: int = 5) -> dict[str, Any]:
    labels = [int(row["label"]) for row in rows]
    latency = [float(row["latency"]) for row in rows]
    global_predictions = _global_zscore(latency)
    rolling_predictions = _rolling_zscore(latency, rolling_window)
    feature_matrix = [[float(row["cpu"]), float(row["latency"]), float(row["qps"])] for row in rows]
    forest = IsolationForest(contamination=sum(labels) / len(labels), random_state=42, n_estimators=100)
    iforest_predictions = [int(value == -1) for value in forest.fit_predict(feature_matrix)]
    return {
        "sample_size": len(rows),
        "anomaly_count": sum(labels),
        "algorithms": {
            "global_zscore": _binary_metrics(labels, global_predictions),
            "rolling_zscore": _binary_metrics(labels, rolling_predictions),
            "isolation_forest": _binary_metrics(labels, iforest_predictions),
        },
        "why_not_accuracy": "accuracy 在异常稀少时会被大量 TN 掩盖；应优先解释 Precision、Recall 和 F1。",
        "why_not_deep_learning": "深度学习需要更多标注、算力和运维成本；本项目的统计基线与 Isolation Forest 更可解释、可复现，适合实习阶段和小规模指标。",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day93 anomaly detection comparison")
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()
    print(json.dumps(compare_detectors(build_demo_series(), args.window), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
