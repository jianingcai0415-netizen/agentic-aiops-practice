"""Day 73: show why an alerted service can be a downstream victim."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from rca_core.topology import ServiceGraph, analyze_propagation


def main() -> None:
    parser = argparse.ArgumentParser(description="Day73: analyze service dependency propagation")
    parser.add_argument("--service", default="service_a")
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--output", type=Path, help="Write paths, candidates, and blast radius")
    args = parser.parse_args()
    week_dir = Path(__file__).resolve().parents[1]
    data_dir = week_dir / "data"
    topology = json.loads((data_dir / "topology.json").read_text(encoding="utf-8"))
    metrics = json.loads((data_dir / "metrics.json").read_text(encoding="utf-8"))
    graph = ServiceGraph.from_records(topology)
    result = analyze_propagation(args.service, topology, metrics, max_depth=args.max_depth)
    result["all_downstream_paths"] = graph.downstream_paths(args.service, args.max_depth)
    result["alert_service_blast_radius"] = graph.blast_radius(args.service, args.max_depth)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("alert_service:", result["alert_service"])
    print("downstream_chain:", " -> ".join(result["downstream_chain"]))
    for candidate in result["propagation_candidates"]:
        print(
            f"candidate={candidate['service']} depth={candidate['depth']} "
            f"weight={candidate['weight']} signals={','.join(candidate['signals'])}"
        )
        print("  paths:", " | ".join(" -> ".join(path) for path in candidate["paths"]))
        print("  upstream_affected:", ", ".join(candidate["blast_radius"]["affected_services"]) or "none")


if __name__ == "__main__":
    main()
