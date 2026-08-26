import json

from rca_core.topology import ServiceGraph, analyze_propagation, get_downstream_chain


def test_propagation_favors_unhealthy_downstream_database(data_dir) -> None:
    topology = json.loads((data_dir / "topology.json").read_text(encoding="utf-8"))
    metrics = json.loads((data_dir / "metrics.json").read_text(encoding="utf-8"))

    result = analyze_propagation("service_a", topology, metrics)

    assert get_downstream_chain("service_a", topology) == ["service_b", "mysql_inventory"]
    assert result["downstream_chain"] == ["service_b", "mysql_inventory"]
    assert result["propagation_candidates"][0]["service"] == "mysql_inventory"
    assert result["propagation_candidates"][0]["weight"] > 0


def test_service_graph_handles_cycles_and_preserves_real_depth() -> None:
    graph = ServiceGraph.from_records(
        {
            "gateway": {"downstream_dependencies": ["service_a"]},
            "service_a": {"downstream_dependencies": ["service_b"]},
            "service_b": {"downstream_dependencies": ["mysql", "service_a"]},
            "mysql": {"downstream_dependencies": []},
        }
    )

    paths = graph.downstream_paths("gateway", max_depth=5)

    assert ["gateway", "service_a", "service_b", "mysql"] in paths
    assert all(len(path) == len(set(path)) for path in paths)
    assert graph.depths_from("gateway")["mysql"] == 3


def test_blast_radius_returns_transitive_upstream_callers() -> None:
    graph = ServiceGraph.from_records(
        {
            "gateway": {"downstream_dependencies": ["service_a"]},
            "service_a": {"downstream_dependencies": ["service_b"]},
            "service_b": {"downstream_dependencies": ["mysql"]},
            "mysql": {"downstream_dependencies": []},
        }
    )

    radius = graph.blast_radius("mysql")

    assert radius["affected_services"] == ["service_b", "service_a", "gateway"]
    assert radius["max_upstream_depth"] == 3
    assert radius["paths"][0][0] == "mysql"
