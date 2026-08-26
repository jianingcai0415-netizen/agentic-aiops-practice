"""Day98：对第 14 周交付物进行可重复的就绪审计。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DAY_DIR = Path(__file__).resolve().parent
WEEK_DIR = DAY_DIR.parent
REPO_DIR = WEEK_DIR.parent
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from interview_tools.course_readiness import build_course_readiness
EXPECTED_DAYS = [
    "day92_aiops_faq",
    "day93_anomaly_detection_faq",
    "day94_llm_agent_faq",
    "day95_python_handwriting",
    "day96_mock_interview",
    "day97_resume_final",
    "day98_final_review",
]
REQUIRED_FILES = {
    "day92_aiops_faq": ["README.md", "latency_troubleshooting.py", "latency_case.json"],
    "day93_anomaly_detection_faq": ["README.md", "anomaly_review.py"],
    "day94_llm_agent_faq": ["README.md", "agent_practice.py", "tool_sequence_case.json"],
    "day95_python_handwriting": ["README.md", "python_practice.py"],
    "day96_mock_interview": ["README.md", "score_interview.py", "sample_answers.json"],
    "day97_resume_final": ["README.md", "check_resume_claims.py", "resume_claims.json"],
    "day98_final_review": ["README.md", "readiness_audit.py"],
}


def audit_readiness(week_dir: str | Path = WEEK_DIR, repo_dir: str | Path = REPO_DIR) -> dict[str, Any]:
    week = Path(week_dir)
    repo = Path(repo_dir)
    missing_days = [day for day in EXPECTED_DAYS if not (week / day).is_dir()]
    missing_files = [
        f"{day}/{filename}"
        for day, filenames in REQUIRED_FILES.items()
        for filename in filenames
        if not (week / day / filename).is_file()
    ]
    empty_readmes = [
        str(path.relative_to(week))
        for path in week.rglob("README.md")
        if not path.read_text(encoding="utf-8").strip()
    ]
    required_repo_evidence = [
        "week11_rca_agent/rca_core/pipeline.py",
        "week12_final_project/aiops_rca/api/app.py",
        "week13_resume_readme_packaging/packaging_tools/readiness.py",
    ]
    missing_evidence = [path for path in required_repo_evidence if not (repo / path).is_file()]
    gaps = {
        "missing_day_directories": missing_days,
        "missing_required_files": missing_files,
        "empty_readmes": empty_readmes,
        "missing_cross_week_evidence": missing_evidence,
    }
    course_readiness = build_course_readiness(repo)
    ready = not any(gaps.values()) and course_readiness["ready"]
    return {
        "ready": ready,
        "week": "week14_interview_sprint",
        "mastered": [
            "以 Metrics/Logs/Traces/Deployments/Topology 组织 RCA 证据链",
            "解释统计异常检测和类不平衡指标",
            "使用结构化工具结果约束 LLM/Agent 输出",
        ] if ready else [],
        "gaps": gaps,
        "course_readiness": course_readiness,
        "next_plan": [
            "从 README 命令逐项运行 Demo 并录制 10 分钟项目讲解。",
            "将本地 JSON 适配器替换为真实 Prometheus、Loki/ES 和 Trace 后端时补充鉴权、超时与审计。",
            "投递前用 Day97 复核简历，不写无法解释或没有证据的技术词。",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Day98 final readiness audit")
    parser.add_argument("--output", type=Path, default=DAY_DIR / "final_readiness_report.json")
    args = parser.parse_args()
    result = audit_readiness()
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ready={result['ready']} output={args.output}")


if __name__ == "__main__":
    main()
