"""将候选根因和证据组装为可审计 RCA 报告。"""

from __future__ import annotations

import json
from typing import Any

from .schema import validate_report


def build_grounded_prompt(
    alert: dict[str, Any],
    evidence: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> str:
    """Build a compact prompt that separates live evidence from historical references."""
    current_items = [item for item in evidence.get("items", []) if item.get("source") != "history"]
    history_items = [item for item in evidence.get("items", []) if item.get("source") == "history"]
    output_schema = {
        "summary": "string",
        "root_cause": "service or component name, or evidence_insufficient",
        "confidence": "number from 0 to 1",
        "evidence_ids": ["IDs copied only from CURRENT INCIDENT EVIDENCE"],
        "actions": ["safe verification or mitigation step"],
    }
    sections = [
        "ROLE\nYou are a senior SRE and Agentic AIOps incident analyst.",
        (
            "TASK\nInfer the most likely root cause from supplied evidence. "
            "Distinguish observation, inference, and uncertainty. Do not invent services, commands, or facts."
        ),
        "ALERT\n" + json.dumps(alert, ensure_ascii=False, indent=2, sort_keys=True),
        "CURRENT INCIDENT EVIDENCE\n" + json.dumps(current_items, ensure_ascii=False, indent=2, sort_keys=True),
        "DETERMINISTIC CANDIDATES\n" + json.dumps(candidates, ensure_ascii=False, indent=2, sort_keys=True),
        (
            "HISTORICAL REFERENCES\n"
            "以下内容只用于类比。不得把历史案例中的服务名、时间、IP、版本或日志当成当前事实。\n"
            + json.dumps(history_items, ensure_ascii=False, indent=2, sort_keys=True)
        ),
        (
            "OUTPUT CONTRACT\nReturn exactly one JSON object and no Markdown. "
            "Every evidence_ids entry must exist in CURRENT INCIDENT EVIDENCE. "
            "When current evidence is insufficient, set root_cause to evidence_insufficient and lower confidence.\n"
            + json.dumps(output_schema, ensure_ascii=False, indent=2)
        ),
    ]
    return "\n\n".join(sections)


def _actions_for(top_candidate: dict[str, Any], alert: dict[str, Any]) -> list[str]:
    rule_hits = set(top_candidate.get("rule_hits", []))
    service = top_candidate["service"]
    actions = [f"在 {alert['starts_at']} 前后检查 {service} 的结构化日志和 Trace。"]
    if "recent_deployment_with_symptom" in rule_hits:
        actions.extend(
            [
                f"核对 {service} 最近发布的版本、配置和变更记录。",
                "由值班工程师确认影响后，评估是否回滚到上一稳定版本；本项目不自动执行回滚。",
            ]
        )
    elif "database_lock_signature" in rule_hits:
        actions.extend(
            [
                f"检查 {service} 的慢查询、长事务、锁等待和连接池使用率。",
                "由数据库负责人确认后处理阻塞事务，并复核 SQL 索引与超时配置。",
            ]
        )
    else:
        actions.extend(
            [
                f"检查 {service} 的下游依赖可用性、超时和熔断指标。",
                "对比告警前后的延迟和错误率，确认是否需要人工升级 Incident。",
            ]
        )
    return actions


def build_report(evidence: dict[str, Any], candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """生成每个候选均可反向定位到 evidence item 的结构化报告。"""
    alert = evidence["alert"]
    fallback = {
        "service": alert["service"],
        "confidence": 0.2,
        "hypothesis": "当前证据不足，不能确认根因。",
        "rule_hits": ["insufficient_evidence"],
        "reasons": ["no RCA rule matched"],
        "evidence_ids": [],
    }
    ranked = candidates or [fallback]
    known_ids = {item["id"] for item in evidence["items"]}
    for candidate in ranked:
        unknown_ids = set(candidate["evidence_ids"]) - known_ids
        if unknown_ids:
            raise ValueError(f"candidate references unknown evidence: {sorted(unknown_ids)}")

    top = ranked[0]
    report = {
        "report_id": f"RCA-{alert['alert_id']}",
        "severity": alert["severity"],
        "alert": alert,
        "root_cause_hypothesis": {
            "service": top["service"],
            "confidence": top["confidence"],
            "summary": top["hypothesis"],
            "evidence_ids": top["evidence_ids"],
        },
        "suspected_root_causes": ranked,
        "evidence": {
            "windows": evidence["windows"],
            "topology": evidence["topology"],
            "source_status": evidence.get("source_status", {}),
            "items": evidence["items"],
        },
        "actions": _actions_for(top, alert),
        "limitations": [
            "本周使用本地 JSON 作为可复现实验数据，不连接真实 Prometheus、日志平台或 Trace 后端。",
            "候选分数是可解释的规则权重，不代表统计因果证明；高风险操作必须由人工确认。",
        ],
    }
    validate_report(report)
    return report
