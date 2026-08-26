from __future__ import annotations

import ast
from hashlib import sha256
import os
from pathlib import Path
from typing import Any

from .common import relative_path


FEATURE_EVIDENCE: dict[str, list[str]] = {
    "时序异常检测": [
        "week04-time-series-anomaly-detection/day23_zscore_detection.py",
        "week04-time-series-anomaly-detection/day24_rolling_zscore_detection.py",
        "week04-time-series-anomaly-detection/day25_isolation_forest.py",
    ],
    "微服务与可观测性": [
        "week05_aiops_observability_basics/day34_load_test/day34_service_a.py",
        "week06_prometheus_grafana_alert/day37_service_a_metrics.py",
        "week07_logs_traces_demo/day43_structured_logs/day43_service_a.py",
    ],
    "可解释 RCA 工程": [
        "week12_final_project/run_demo.py",
        "week12_final_project/aiops_rca/agent/service.py",
        "week12_final_project/aiops_rca/api/app.py",
        "week12_final_project/tests/test_api.py",
    ],
    "RAG 历史案例检索": [
        "week10_rag_incident_knowledge_base/day66_chunking/chunk_incidents.py",
        "week10_rag_incident_knowledge_base/day67_vector_search/vector_search.py",
        "week10_rag_incident_knowledge_base/day69_hybrid_filtering/hybrid_search.py",
    ],
}


def _existing_evidence(repo_root: Path, candidates: list[str]) -> list[str]:
    return [candidate for candidate in candidates if (repo_root / candidate).is_file()]


def _iter_python_files(root: Path):
    skip = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
    for directory, subdirs, files in os.walk(root):
        subdirs[:] = [name for name in subdirs if name not in skip]
        for filename in files:
            if filename.endswith(".py"):
                yield Path(directory) / filename


def _python_evidence(path: Path, root: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    functions: list[str] = []
    classes: list[str] = []
    syntax_error: str | None = None
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        syntax_error = f"line {exc.lineno}: {exc.msg}"
    else:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(node.name)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)
    return {
        "path": relative_path(path, root),
        "size_bytes": len(raw),
        "sha256": sha256(raw).hexdigest(),
        "line_count": len(text.splitlines()),
        "functions": sorted(set(functions)),
        "classes": sorted(set(classes)),
        "syntax_error": syntax_error,
        "is_test": path.name.startswith("test_") or "tests" in path.parts,
    }


def build_inventory(repo_root: Path) -> dict[str, Any]:
    """Create an inventory using only files that exist in the repository."""
    root = repo_root.resolve()
    weeks = sorted(path.name for path in root.iterdir() if path.is_dir() and path.name.startswith("week"))
    features = {
        name: _existing_evidence(root, candidates)
        for name, candidates in FEATURE_EVIDENCE.items()
    }
    features = {name: files for name, files in features.items() if files}
    evidence_files = sorted({file for files in features.values() for file in files})
    test_files = sorted(
        relative_path(path, root)
        for path in (root / "week12_final_project" / "tests").glob("test_*.py")
    )
    file_evidence = [_python_evidence(path, root) for path in sorted(_iter_python_files(root))]
    return {
        "project_root": str(root),
        "weeks": weeks,
        "evidence_files": evidence_files,
        "features": features,
        "week12_test_files": test_files,
        "main_project": "week12_final_project",
        "file_evidence": file_evidence,
        "statistics": {
            "python_file_count": len(file_evidence),
            "test_file_count": sum(item["is_test"] for item in file_evidence),
            "python_line_count": sum(item["line_count"] for item in file_evidence),
            "syntax_error_count": sum(item["syntax_error"] is not None for item in file_evidence),
            "indexed_bytes": sum(item["size_bytes"] for item in file_evidence),
        },
    }


def build_highlights(inventory: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
    """Return three resume-ready highlights whose cited files are real."""
    features = inventory["features"]
    choices = [
        (
            "核心项目：可解释 Agentic AIOps RCA 服务",
            "将告警、拓扑、指标、发布、日志和历史案例组织为固定证据链，输出带根因候选、证据与人工复核边界的结构化 RCA 报告。",
            features.get("可解释 RCA 工程", []),
            ["FastAPI", "RCA", "Tool Calling", "结构化输出"],
        ),
        (
            "核心项目：时序指标异常检测模块",
            "对比全局 Z-score、Rolling Z-score 和 Isolation Forest，使用带标签的模拟异常数据观察误报、漏报与 F1 差异。",
            features.get("时序异常检测", []),
            ["Pandas", "scikit-learn", "异常检测", "F1"],
        ),
        (
            "辅助项目：微服务可观测性与历史案例检索",
            "用 FastAPI 模拟服务调用链，并把指标、结构化日志、链路上下文和 RAG 案例作为后续诊断的证据来源。",
            features.get("微服务与可观测性", []) + features.get("RAG 历史案例检索", []),
            ["Prometheus", "结构化日志", "RAG", "trace_id"],
        ),
    ]
    highlights: list[dict[str, Any]] = []
    for title, summary, evidence, keywords in choices:
        existing = [file for file in evidence if (repo_root / file).is_file()]
        if existing:
            highlights.append({"title": title, "summary": summary, "keywords": keywords, "evidence": existing})
    return highlights
