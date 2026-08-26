"""Repository-backed coverage audit for the complete fourteen-week curriculum."""

from __future__ import annotations

from pathlib import Path
from typing import Any


CAPABILITY_EVIDENCE = {
    "anomaly_detection": ["week04-time-series-anomaly-detection/day27_metric_anomaly_detection/detector.py"],
    "observability": ["week06_prometheus_grafana_alert/day37_service_a_metrics.py", "week07_logs_traces_demo/day47_trace_log_correlation"],
    "llm_agent": ["week08_llm_alert_summarizer", "week09_agent_tool_calling"],
    "rag": ["week10_rag_incident_knowledge_base/day69_hybrid_filtering/hybrid_search.py"],
    "rca_engineering": ["week11_rca_agent/rca_core/pipeline.py", "week12_final_project/aiops_rca/api/app.py"],
}


def build_course_readiness(repo_dir: Path) -> dict[str, Any]:
    weeks: dict[int, str] = {}
    for path in repo_dir.iterdir():
        if not path.is_dir() or not path.name.startswith("week"):
            continue
        digits = "".join(character for character in path.name[4:6] if character.isdigit())
        if digits:
            weeks[int(digits)] = path.name
    missing = [number for number in range(1, 15) if number not in weeks]
    capabilities: dict[str, dict[str, Any]] = {}
    for name, paths in CAPABILITY_EVIDENCE.items():
        existing = [path for path in paths if (repo_dir / path).exists()]
        capabilities[name] = {"status": "covered" if existing else "missing", "evidence": existing}
    return {
        "covered_week_count": len([number for number in range(1, 15) if number in weeks]),
        "covered_weeks": {f"week{number:02d}": weeks[number] for number in sorted(weeks) if 1 <= number <= 14},
        "missing_weeks": [f"week{number:02d}" for number in missing],
        "capabilities": [name for name, result in capabilities.items() if result["status"] == "covered"],
        "capability_evidence": capabilities,
        "ready": not missing and all(result["status"] == "covered" for result in capabilities.values()),
    }
