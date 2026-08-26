import argparse
import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_TOPOLOGY_FILE = BASE_DIR / "service_topology.json"


def load_topology(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise TypeError("service_topology.json must be a JSON object.")

    return data


def normalize_service_name(service: str) -> str:
    return service.strip().lower()


def extract_dependency_names(dependencies: list[dict[str, Any]]) -> list[str]:
    return [str(item.get("name")) for item in dependencies if item.get("name")]


def build_blast_radius(node: dict[str, Any]) -> dict[str, Any]:
    upstream_callers = node.get("upstream_callers", [])

    affected_callers = [
        {
            "name": caller.get("name"),
            "type": caller.get("type"),
            "failure_impact": caller.get("failure_impact"),
        }
        for caller in upstream_callers
    ]

    return {
        "affected_upstream_count": len(affected_callers),
        "affected_upstream_callers": affected_callers,
    }


def build_rca_hints(node: dict[str, Any]) -> list[str]:
    hints: list[str] = []

    downstream = node.get("downstream_dependencies", [])
    upstream = node.get("upstream_callers", [])

    if downstream:
        names = ", ".join(extract_dependency_names(downstream))
        hints.append(
            f"If {node.get('service_name')} is slow, first inspect downstream dependencies: {names}."
        )
    else:
        hints.append(
            f"{node.get('service_name')} has no downstream dependency in topology; it may be a leaf/root-cause candidate."
        )

    if upstream:
        names = ", ".join(extract_dependency_names(upstream))
        hints.append(
            f"If {node.get('service_name')} is down, upstream callers may be affected: {names}."
        )

    if node.get("criticality") == "critical":
        hints.append(
            "This is a critical component; prioritize metrics and error-log inspection."
        )

    return hints


def query_dependencies(
    service: str,
    topology_file: Path = DEFAULT_TOPOLOGY_FILE,
) -> dict[str, Any]:
    service_key = normalize_service_name(service)

    if not topology_file.exists():
        return {
            "tool_name": "query_dependencies",
            "status": "error",
            "error_type": "topology_file_not_found",
            "message": f"Topology file not found: {topology_file}",
        }

    try:
        topology = load_topology(topology_file)
    except (json.JSONDecodeError, ValueError) as exc:
        return {
            "tool_name": "query_dependencies",
            "status": "error",
            "error_type": "invalid_topology_file",
            "message": str(exc),
        }

    node = topology.get(service_key)
    if node is None:
        return {
            "tool_name": "query_dependencies",
            "status": "not_found",
            "service": service,
            "available_services": sorted(topology.keys()),
            "message": "Service not found in topology graph.",
            "next_recommended_tools": ["check_service_name", "query_metrics"],
        }

    downstream = node.get("downstream_dependencies", [])
    upstream = node.get("upstream_callers", [])

    downstream_names = extract_dependency_names(downstream)
    upstream_names = extract_dependency_names(upstream)

    next_recommended_tools: list[dict[str, str]] = []

    for dependency_name in downstream_names:
        next_recommended_tools.append(
            {
                "tool": "query_metrics",
                "service": dependency_name,
                "reason": "Check whether downstream dependency is the real bottleneck.",
            }
        )
        next_recommended_tools.append(
            {
                "tool": "search_error_logs",
                "service": dependency_name,
                "reason": "Search dependency error logs for direct failure evidence.",
            }
        )

    return {
        "tool_name": "query_dependencies",
        "status": "ok",
        "service": service_key,
        "node": {
            "service_name": node.get("service_name"),
            "display_name": node.get("display_name"),
            "service_type": node.get("service_type"),
            "owner": node.get("owner"),
            "criticality": node.get("criticality"),
            "description": node.get("description"),
        },
        "downstream_dependencies": downstream,
        "upstream_callers": upstream,
        "graph_summary": {
            "downstream_count": len(downstream),
            "upstream_count": len(upstream),
            "downstream_names": downstream_names,
            "upstream_names": upstream_names,
            "is_leaf_node": len(downstream) == 0,
            "is_entry_node": len(upstream) == 0,
        },
        "blast_radius": build_blast_radius(node),
        "rca_hints": build_rca_hints(node),
        "next_recommended_tools": next_recommended_tools,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query service topology dependencies for AIOps Agent."
    )
    parser.add_argument("--service", required=True)
    parser.add_argument("--topology-file", type=Path, default=DEFAULT_TOPOLOGY_FILE)

    args = parser.parse_args()

    result = query_dependencies(
        service=args.service,
        topology_file=args.topology_file,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
