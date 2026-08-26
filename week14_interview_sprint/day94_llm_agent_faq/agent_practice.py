"""Day94：验证固定流程 Agent 是否按证据边界调用工具。"""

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

from interview_tools.agent_evaluation import evaluate_agent_case

EXPECTED_SEQUENCE = ["query_topology", "query_metrics", "query_deployments", "query_logs"]


def validate_tool_sequence(plan: list[dict[str, Any]], evidence: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    available_services = set(evidence.get("services", []))
    sequence = [item.get("tool") for item in plan]
    if sequence != EXPECTED_SEQUENCE:
        errors.append(f"工具调用顺序应为 {EXPECTED_SEQUENCE}，实际为 {sequence}。")
    for item in plan:
        service = item.get("arguments", {}).get("service")
        if service and service not in available_services:
            errors.append(f"服务 {service} 不存在于已收集证据中，拒绝凭空扩展排查范围。")
    agent_evaluation = evaluate_agent_case(
        plan,
        evidence,
        {"required_tools": EXPECTED_SEQUENCE, "human_approval_required": True},
    )
    for error in agent_evaluation["errors"]:
        if error not in errors:
            errors.append(error)
    return {
        "valid": not errors,
        "errors": errors,
        "sequence": sequence,
        "next_action": "summarize_with_evidence" if not errors else "repair_plan_before_execution",
        "grounding_rule": "最终结论只能引用工具返回的服务、指标、日志签名与历史案例。",
        "agent_evaluation": agent_evaluation,
        "execution_boundary": "只读查询工具可自动执行；重启、回滚、删除和 Shell 命令必须人工审批。",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day94 fixed tool sequence validator")
    parser.add_argument("--input", type=Path, default=DAY_DIR / "tool_sequence_case.json")
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    print(json.dumps(validate_tool_sequence(payload["plan"], payload["evidence"]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
