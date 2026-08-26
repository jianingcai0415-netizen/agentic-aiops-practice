"""Day92：把“线上延迟升高怎么排查”落实为可审计的判断练习。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DAY_DIR = Path(__file__).resolve().parent


def troubleshoot_latency(evidence: dict[str, Any]) -> dict[str, Any]:
    """按 Metrics -> Traces -> Logs 的顺序给出延迟排查决策。"""
    metrics = evidence.get("metrics", {})
    traces = evidence.get("traces", [])
    logs = evidence.get("logs", [])
    steps: list[str] = []
    used: list[str] = []
    p95 = float(metrics.get("p95_latency_seconds", 0.0))
    error_rate = float(metrics.get("error_rate", 0.0))
    if p95 <= 1.0 and error_rate <= 0.05:
        return {
            "status": "observe",
            "suspected_root": None,
            "evidence_used": ["metrics"],
            "decision_steps": ["Metrics: P95 和错误率均未越过演示阈值，先观察并保留时间窗口。"],
        }
    used.append("metrics")
    steps.append(f"Metrics: P95={p95:.2f}s，错误率={error_rate:.1%}，确认用户请求已受损。")
    slow = max(traces, key=lambda item: float(item.get("duration_seconds", 0.0)), default=None)
    suspected_root = None
    if slow:
        used.append("traces")
        suspected_root = slow.get("downstream") or slow.get("service")
        steps.append(
            "Traces: 最慢调用为 "
            f"{slow.get('service', 'unknown')} -> {suspected_root}，"
            f"耗时 {float(slow.get('duration_seconds', 0.0)):.2f}s。"
        )
    matching_logs = [row for row in logs if row.get("level") in {"ERROR", "CRITICAL"}]
    if matching_logs:
        used.append("logs")
        log = next((row for row in matching_logs if row.get("service") == suspected_root), matching_logs[0])
        suspected_root = log.get("service", suspected_root)
        steps.append(f"Logs: {suspected_root} 出现错误证据：{log.get('message', 'unknown error')}。")
    return {
        "status": "investigate",
        "suspected_root": suspected_root,
        "evidence_used": used,
        "decision_steps": steps,
        "next_check": "结合最近发布记录与 trace_id 进行 RCA，处置动作需人工确认。",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day92 latency troubleshooting practice")
    parser.add_argument("--input", type=Path, default=DAY_DIR / "latency_case.json")
    args = parser.parse_args()
    evidence = json.loads(args.input.read_text(encoding="utf-8"))
    print(json.dumps(troubleshoot_latency(evidence), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
