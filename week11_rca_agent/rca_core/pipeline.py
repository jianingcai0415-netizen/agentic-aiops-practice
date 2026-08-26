"""Week 11 RCA 端到端流水线与命令行入口。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .evidence import collect_evidence
from .reporting import build_grounded_prompt, build_report
from .rules import apply_rules
from .structured_output import parse_grounded_report


WEEK_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = WEEK_DIR / "data"
DEFAULT_REPORTS_DIR = WEEK_DIR / "reports"


def _load_alerts(data_dir: Path) -> list[dict[str, Any]]:
    return json.loads((data_dir / "alerts.json").read_text(encoding="utf-8"))


class RCAWorkflow:
    """One auditable boundary for deterministic RCA and optional LLM enrichment."""

    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR, *, mode: str = "deterministic", provider: Any = None) -> None:
        if mode not in {"deterministic", "llm"}:
            raise ValueError("mode must be deterministic or llm")
        if mode == "llm" and provider is None:
            raise ValueError("provider is required in llm mode")
        self.data_dir = Path(data_dir)
        self.mode = mode
        self.provider = provider

    def analyze(self, alert: dict[str, Any]) -> dict[str, Any]:
        evidence = collect_evidence(alert, self.data_dir)
        candidates = apply_rules(evidence)
        report = build_report(evidence, candidates)
        report["generation"] = {
            "mode": self.mode,
            "status": "completed",
            "deterministic_baseline_retained": True,
        }
        if self.mode == "deterministic":
            return report

        prompt = build_grounded_prompt(report["alert"], evidence, candidates)
        current_ids = {
            item["id"] for item in evidence["items"] if item.get("source") != "history"
        }
        try:
            response = self.provider.complete(prompt)
            assessment = parse_grounded_report(response.content, current_ids)
        except Exception as exc:
            report["generation"].update(
                {
                    "status": "fallback",
                    "failure_type": type(exc).__name__,
                    "reason": "LLM enrichment failed; deterministic evidence report was retained.",
                }
            )
            return report

        report["llm_assessment"] = assessment
        report["generation"].update(
            {
                "provider_model": getattr(response, "model", "unknown"),
                "provider_attempts": getattr(response, "attempts", 1),
                "request_id": getattr(response, "request_id", None),
                "usage": getattr(response, "usage", {}),
            }
        )
        return report


def run_pipeline(alert_id: str, data_dir: Path = DEFAULT_DATA_DIR) -> dict[str, Any]:
    """为单个告警执行：证据收集 -> 规则推断 -> 可审计报告。"""
    alerts = _load_alerts(data_dir)
    alert = next((item for item in alerts if item["alert_id"] == alert_id), None)
    if alert is None:
        raise ValueError(f"unknown alert_id: {alert_id}")
    return RCAWorkflow(data_dir).analyze(alert)


def save_report(report: dict[str, Any], reports_dir: Path = DEFAULT_REPORTS_DIR) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    output = reports_dir / f"{report['alert']['alert_id']}_rca_report.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return output


def run_all(data_dir: Path = DEFAULT_DATA_DIR, reports_dir: Path = DEFAULT_REPORTS_DIR) -> list[dict[str, Any]]:
    workflow = RCAWorkflow(data_dir)
    reports = run_scenarios(_load_alerts(data_dir), workflow)
    for report in reports:
        save_report(report, reports_dir)
    return reports


def run_scenarios(scenarios: list[dict[str, Any]], workflow: RCAWorkflow) -> list[dict[str, Any]]:
    """Analyze a batch while preserving input order for reproducible evaluation."""
    return [workflow.analyze(alert) for alert in scenarios]


def main() -> None:
    parser = argparse.ArgumentParser(description="Week 11 explainable RCA pipeline")
    parser.add_argument("--alert-id", help="Single alert ID. Omit to run all scenarios.")
    args = parser.parse_args()
    reports = [run_pipeline(args.alert_id)] if args.alert_id else run_all()
    for report in reports:
        root = report["root_cause_hypothesis"]
        print(
            f"{report['alert']['alert_id']}: root={root['service']} "
            f"confidence={root['confidence']}"
        )


if __name__ == "__main__":
    main()
