"""Day96：将模拟面试自评转换为结构化反馈。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DAY_DIR = Path(__file__).resolve().parent
WEEK_DIR = DAY_DIR.parent
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from interview_tools.mock_interview import score_mock_interview
QUESTION_FOCUS = {
    "Q01": "Metrics、Logs、Traces 三类证据的分工与联合排查",
    "Q02": "LLM 边界、结构化输出与 Human-in-the-loop",
    "Q03": "异常检测算法选择与 Precision/Recall/F1",
    "Q04": "固定流程 Agent 的工具链与可审计性",
    "Q05": "RAG 标签过滤、引用与反幻觉机制",
}


def score_interview(payload: dict[str, Any]) -> dict[str, Any]:
    answers = payload.get("answers", [])
    total = sum(int(item.get("score", 0)) for item in answers)
    max_score = len(answers) * 5
    feedback: list[str] = []
    for item in answers:
        score = int(item.get("score", 0))
        question_id = str(item.get("question_id", ""))
        if score < 3:
            feedback.append(f"{question_id} 建议补强：{QUESTION_FOCUS.get(question_id, '补充具体项目证据与边界说明')}。")
    if not any("Human-in-the-loop" in text for text in feedback) and any(item.get("question_id") == "Q02" and int(item.get("score", 0)) < 5 for item in answers):
        feedback.append("Q02 建议明确：报告只提供建议，高危修复必须由 Human-in-the-loop 审批。")
    ratio = total / max_score if max_score else 0.0
    result = {
        "candidate": payload.get("candidate", "anonymous"),
        "total_score": total,
        "max_score": max_score,
        "score_ratio": round(ratio, 2),
        "decision": "ready" if ratio >= 0.8 else "needs_review",
        "feedback": feedback or ["回答覆盖完整；下一轮重点练习用真实文件和测试结果支撑论述。"],
        "next_round": [item["question_id"] for item in answers if int(item.get("score", 0)) < 3],
    }
    rubric = payload.get("rubric")
    if rubric is not None:
        result["rubric_evaluation"] = score_mock_interview(answers, rubric)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Day96 mock interview scorecard")
    parser.add_argument("--input", type=Path, default=DAY_DIR / "sample_answers.json")
    parser.add_argument("--output", type=Path, default=DAY_DIR / "mock_interview_feedback.json")
    args = parser.parse_args()
    result = score_interview(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"score={result['total_score']}/{result['max_score']} decision={result['decision']} output={args.output}")


if __name__ == "__main__":
    main()
