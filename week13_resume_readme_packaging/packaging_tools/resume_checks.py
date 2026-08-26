from __future__ import annotations

import re
import json
from pathlib import Path
from typing import Any


REQUIRED_KEYWORDS = ["AIOps", "LLM Agent", "Tool Calling", "RAG", "RCA", "Prometheus"]


def build_resume_descriptions(inventory: dict[str, Any]) -> dict[str, str]:
    available = set(inventory.get("features", {}))
    if "可解释 RCA 工程" not in available:
        raise ValueError("缺少可解释 RCA 工程证据，不能生成简历主项目描述。")
    concise = (
        "Agentic AIOps 根因分析系统：基于 FastAPI 与本地证据适配器构建告警到 RCA 报告的诊断链路，"
        "融合指标、结构化日志、发布记录、服务拓扑和历史案例，并保留人工审批边界。"
    )
    detailed = (
        "- 构建 Agentic AIOps RCA Demo：以 FastAPI 暴露健康检查与分析接口，使用确定性规则对告警、指标、"
        "日志、发布与拓扑证据进行根因候选排序。\n"
        "- 将 Prometheus 指标、结构化日志、部署记录与服务依赖封装为 Tool Calling 风格的 JSON 工具输出；"
        "LLM Agent 只在证据约束下负责摘要，不直接执行高危修复。\n"
        "- 设计 RAG 历史故障案例检索流程，结合 chunk、向量相似度与 metadata filter，为 RCA 报告提供可追溯参考。"
    )
    return {"concise": concise, "detailed": detailed}


def audit_resume_claims(text: str, keyword_evidence: dict[str, list[str]]) -> dict[str, Any]:
    unsupported: list[str] = []
    for percentage in re.findall(r"\b\d+(?:\.\d+)?%", text):
        unsupported.append(percentage)
    missing_evidence = [
        keyword
        for keyword in keyword_evidence
        if keyword in text and not keyword_evidence[keyword]
    ]
    return {
        "passed": not unsupported and not missing_evidence,
        "unsupported_claims": unsupported,
        "missing_evidence": missing_evidence,
        "matched_keywords": [keyword for keyword in keyword_evidence if keyword in text],
    }


def _read_json_path(payload: Any, json_path: str) -> Any:
    current = payload
    for part in json_path.split("."):
        if isinstance(current, list):
            current = current[int(part)]
        elif isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(json_path)
    return current


def verify_claim_records(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify quantified resume claims against explicit JSON artifacts."""
    rows: list[dict[str, Any]] = []
    for claim in claims:
        row = dict(claim)
        try:
            path = Path(claim["evidence_path"])
            payload = json.loads(path.read_text(encoding="utf-8"))
            value = _read_json_path(payload, claim["json_path"])
            row["verified_value"] = value
            row["status"] = "verified" if value == claim["expected_value"] else "contradicted"
            row["evidence_sha256"] = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
        except (KeyError, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
            row["status"] = "unverifiable"
            row["error_type"] = type(exc).__name__
        rows.append(row)
    return {
        "passed": all(row["status"] == "verified" for row in rows),
        "claims": rows,
        "unverified_count": sum(row["status"] != "verified" for row in rows),
    }
