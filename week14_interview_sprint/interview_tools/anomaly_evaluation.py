"""Metrics that make class imbalance and anomaly detector trade-offs explicit."""

from __future__ import annotations

from typing import Sequence


def evaluate_binary_predictions(labels: Sequence[int], predictions: Sequence[int]) -> dict[str, object]:
    if len(labels) != len(predictions) or not labels:
        raise ValueError("labels and predictions must have the same non-zero length")
    if any(value not in {0, 1} for value in [*labels, *predictions]):
        raise ValueError("labels and predictions must contain only 0 or 1")
    tp = sum(actual == 1 and predicted == 1 for actual, predicted in zip(labels, predictions))
    fp = sum(actual == 0 and predicted == 1 for actual, predicted in zip(labels, predictions))
    fn = sum(actual == 1 and predicted == 0 for actual, predicted in zip(labels, predictions))
    tn = sum(actual == 0 and predicted == 0 for actual, predicted in zip(labels, predictions))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(labels)
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return {
        "sample_count": len(labels),
        "positive_count": sum(labels),
        "confusion_matrix": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
        "specificity": round(specificity, 4),
    }
