"""Generate Mermaid sources and validate the required RCA nodes."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import write_json
from packaging_tools.diagrams import build_agent_flow, build_system_architecture, validate_mermaid


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate reusable Mermaid diagrams for the Week13 portfolio.")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).with_name("artifacts"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    system = build_system_architecture()
    agent = build_agent_flow()
    (args.output_dir / "system_architecture.mmd").write_text(system, encoding="utf-8")
    (args.output_dir / "agent_diagnostic_flow.mmd").write_text(agent, encoding="utf-8")
    validation = {
        "system_architecture": validate_mermaid(system, ["Prometheus", "Logs", "Traces", "RAG", "RCA Report"]),
        "agent_flow": validate_mermaid(agent, ["拓扑", "指标", "发布", "日志", "RAG", "RCA Report"]),
    }
    output = write_json(args.output_dir / "diagram_validation.json", validation)
    print(f"Saved Mermaid artifacts to: {args.output_dir}")
    print(f"Validation: {output}")


if __name__ == "__main__":
    main()
