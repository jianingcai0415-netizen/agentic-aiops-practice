from __future__ import annotations

from typing import Any
from hashlib import sha256
from pathlib import Path


REQUIRED_AUDITS = ("inventory", "readme", "resume", "demo", "repository")


def build_portfolio_readiness(audits: dict[str, dict[str, Any]]) -> dict[str, Any]:
    blockers: list[str] = []
    checks: dict[str, str] = {}
    for name in REQUIRED_AUDITS:
        result = audits.get(name, {"status": "fail", "blockers": ["missing audit"]})
        status = result.get("status", "fail")
        checks[name] = status
        if status != "pass":
            blockers.extend(result.get("blockers", [f"{name} audit failed"]))
    return {
        "ready_for_github": not blockers,
        "checks": checks,
        "blockers": blockers,
        "interview_readiness": {
            "five_minute_outline": ["背景与问题", "证据链架构", "可解释 RCA 结果", "安全边界与下一步"],
            "honest_limitations": ["默认数据源是本地 JSON", "规则评分不是统计因果证明", "修复建议必须经过人工审批"],
        },
    }


def build_portfolio_manifest(
    artifacts: dict[str, Path],
    *,
    source_paths: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for name, path in sorted(artifacts.items()):
        if not path.is_file():
            rows.append({"name": name, "path": str(path), "status": "missing", "sources": []})
            continue
        raw = path.read_bytes()
        rows.append(
            {
                "name": name,
                "path": str(path),
                "status": "available",
                "size_bytes": len(raw),
                "sha256": sha256(raw).hexdigest(),
                "sources": (source_paths or {}).get(name, []),
            }
        )
    return {
        "artifact_count": len(rows),
        "available_count": sum(row["status"] == "available" for row in rows),
        "artifacts": rows,
        "traceable": all(row["status"] == "available" and row["sources"] for row in rows),
    }
