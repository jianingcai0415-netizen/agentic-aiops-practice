from pathlib import Path

from packaging_tools.diagrams import build_agent_flow, build_system_architecture, validate_mermaid


def test_system_architecture_contains_required_observability_and_rca_nodes() -> None:
    diagram = build_system_architecture()
    validation = validate_mermaid(diagram, ["Prometheus", "Logs", "Traces", "RAG", "RCA Report"])

    assert validation["valid"] is True
    assert validation["missing_labels"] == []


def test_agent_flow_has_fixed_evidence_collection_order() -> None:
    diagram = build_agent_flow()

    assert diagram.index("拓扑") < diagram.index("指标") < diagram.index("发布") < diagram.index("日志")


def test_validator_rejects_non_mermaid_text() -> None:
    assert validate_mermaid("plain text", ["Alert"])["valid"] is False
