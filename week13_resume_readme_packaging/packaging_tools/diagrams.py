from __future__ import annotations

from typing import Any, Iterable


def build_system_architecture() -> str:
    return """flowchart LR
    Client[Client / Alertmanager] --> Alert[Alert JSON]
    Service[FastAPI service_a -> service_b] --> Metrics[Prometheus Metrics]
    Service --> Logs[Structured Logs]
    Service --> Traces[Trace Context]
    Metrics --> Prometheus[Prometheus]
    Prometheus --> Dashboard[Grafana]
    Alert --> Agent[RCA Agent]
    Metrics --> Agent
    Logs --> Agent
    Traces --> Agent
    Deploy[Deployment Records] --> Agent
    Topology[Service Topology] --> Agent
    RAG[Historical Incident RAG] --> Agent
    Agent --> Report[RCA Report]
    Report --> Review[Human Review]
"""


def build_agent_flow() -> str:
    return """flowchart TD
    Start[Receive Alert] --> Topology[1. 查询拓扑]
    Topology --> Metrics[2. 查询指标]
    Metrics --> Deployment[3. 查询发布]
    Deployment --> Logs[4. 查询日志]
    Logs --> History[5. 检索历史案例 RAG]
    History --> Score[Rule-based evidence scoring]
    Score --> Report[Generate RCA Report]
    Report --> Human[Human-in-the-loop review]
"""


def validate_mermaid(source: str, required_labels: Iterable[str]) -> dict[str, Any]:
    missing = [label for label in required_labels if label not in source]
    return {
        "valid": source.lstrip().startswith(("flowchart", "sequenceDiagram", "graph")) and not missing,
        "missing_labels": missing,
        "line_count": len(source.splitlines()),
    }
