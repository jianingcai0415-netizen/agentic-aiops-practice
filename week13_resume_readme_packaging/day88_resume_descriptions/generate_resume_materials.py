"""Generate verifiable concise and detailed resume descriptions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.inventory import build_inventory
from packaging_tools.resume_checks import REQUIRED_KEYWORDS, audit_resume_claims, build_resume_descriptions


def _keyword_evidence(inventory: dict[str, object]) -> dict[str, list[str]]:
    features = inventory["features"]
    assert isinstance(features, dict)
    return {
        "AIOps": list(features.get("可解释 RCA 工程", [])),
        "LLM Agent": ["week08_llm_alert_summarizer/day54_alert_summary_cli/summarize_alert.py"],
        "Tool Calling": ["week09_agent_tool_calling/day62_fixed_workflow_agent/fixed_rca_agent.py"],
        "RAG": list(features.get("RAG 历史案例检索", [])),
        "RCA": list(features.get("可解释 RCA 工程", [])),
        "Prometheus": ["week06_prometheus_grafana_alert/day37_service_a_metrics.py"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate checked resume descriptions from repository evidence.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--markdown-output", type=Path, default=Path(__file__).with_name("resume_descriptions.md"))
    parser.add_argument("--audit-output", type=Path, default=Path(__file__).with_name("resume_consistency_report.json"))
    args = parser.parse_args()

    inventory = build_inventory(args.repo_root)
    descriptions = build_resume_descriptions(inventory)
    keyword_evidence = _keyword_evidence(inventory)
    missing_paths = [path for paths in keyword_evidence.values() for path in paths if not (args.repo_root / path).is_file()]
    text = "# 简历项目描述\n\n## 简洁版\n\n" + descriptions["concise"] + "\n\n## 详细版\n\n" + descriptions["detailed"] + "\n"
    args.markdown_output.write_text(text, encoding="utf-8")
    audit = audit_resume_claims(text, keyword_evidence)
    audit["required_keywords"] = REQUIRED_KEYWORDS
    audit["missing_evidence_paths"] = missing_paths
    audit["passed"] = audit["passed"] and not missing_paths
    output = write_json(args.audit_output, audit)
    print(f"Resume audit passed: {audit['passed']}")
    print(f"Saved: {args.markdown_output} and {output}")


if __name__ == "__main__":
    main()
