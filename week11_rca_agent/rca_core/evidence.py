"""Collect, filter, normalize, and audit multi-source RCA evidence."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from .adapters import JsonEvidenceAdapter, build_local_adapters
from .schema import parse_timestamp, validate_alert, validate_evidence_item
from .topology import ServiceGraph, analyze_propagation, metric_signals


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def derive_windows(alert: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Build asymmetric evidence windows around the alert time."""

    alert_time = parse_timestamp(alert["starts_at"])
    return {
        "metrics": {"start": _iso(alert_time - timedelta(minutes=10)), "end": _iso(alert_time + timedelta(minutes=5))},
        "logs": {"start": _iso(alert_time - timedelta(minutes=10)), "end": _iso(alert_time + timedelta(minutes=5))},
        "traces": {"start": _iso(alert_time - timedelta(minutes=10)), "end": _iso(alert_time + timedelta(minutes=5))},
        "deployments": {"start": _iso(alert_time - timedelta(hours=24)), "end": _iso(alert_time + timedelta(minutes=5))},
    }


def _item(
    item_id: str,
    source: str,
    service: str,
    observed_at: str,
    summary: str,
    details: dict[str, Any],
    status: str = "ok",
) -> dict[str, Any]:
    return validate_evidence_item(
        {
            "id": item_id,
            "source": source,
            "service": service,
            "observed_at": observed_at,
            "status": status,
            "summary": summary,
            "details": details,
        }
    )


def _within(timestamp: str, start: str, end: str) -> bool:
    return parse_timestamp(start) <= parse_timestamp(timestamp) <= parse_timestamp(end)


def _top_errors(
    logs: list[dict[str, Any]],
    service: str,
    start: str,
    end: str,
    limit: int = 5,
) -> list[dict[str, Any]]:
    matched = [
        row for row in logs
        if row.get("service") == service
        and str(row.get("level", "")).upper() in {"ERROR", "CRITICAL"}
        and isinstance(row.get("timestamp"), str)
        and _within(row["timestamp"], start, end)
    ]
    signatures = [str(row.get("error_signature") or row.get("event") or "unknown_error") for row in matched]
    counts = Counter(signatures)
    result: list[dict[str, Any]] = []
    for signature, count in counts.most_common(limit):
        rows = [row for row, row_signature in zip(matched, signatures) if row_signature == signature]
        latest = max(rows, key=lambda row: parse_timestamp(row["timestamp"]))
        result.append(
            {
                "error_signature": signature,
                "count": count,
                "first_seen": min(row["timestamp"] for row in rows),
                "last_seen": latest["timestamp"],
                "trace_ids": sorted({row["trace_id"] for row in rows if row.get("trace_id")}),
                "sample_log": latest,
            }
        )
    return result


def _recent_deployments(
    deployments: list[dict[str, Any]],
    service: str,
    start: str,
    end: str,
    alert_time: str,
) -> list[dict[str, Any]]:
    alert_dt = parse_timestamp(alert_time)
    result: list[dict[str, Any]] = []
    for deployment in deployments:
        finished_at = deployment.get("deploy_end_time")
        if deployment.get("service") != service or not isinstance(finished_at, str):
            continue
        if not _within(finished_at, start, end):
            continue
        minutes_before_alert = round((alert_dt - parse_timestamp(finished_at)).total_seconds() / 60, 2)
        enriched = dict(deployment)
        enriched["minutes_before_alert"] = minutes_before_alert
        if 0 <= minutes_before_alert <= 30:
            enriched["causality_hint"] = "high"
        elif 0 <= minutes_before_alert <= 360:
            enriched["causality_hint"] = "medium"
        else:
            enriched["causality_hint"] = "low"
        result.append(enriched)
    return sorted(result, key=lambda row: parse_timestamp(row["deploy_end_time"]), reverse=True)


def _matching_traces(
    traces: list[dict[str, Any]],
    services: set[str],
    start: str,
    end: str,
) -> list[dict[str, Any]]:
    result = []
    for trace in traces:
        timestamp = trace.get("timestamp") or trace.get("start_time")
        if not isinstance(timestamp, str) or not _within(timestamp, start, end):
            continue
        trace_services = set(trace.get("services", []))
        if trace.get("service"):
            trace_services.add(trace["service"])
        if trace_services & services:
            result.append(trace)
    return result


def _tokenize_signatures(signatures: Iterable[str]) -> set[str]:
    separators = "_-:/.()[]"
    tokens: set[str] = set()
    for signature in signatures:
        normalized = signature.lower()
        for separator in separators:
            normalized = normalized.replace(separator, " ")
        tokens.update(token for token in normalized.split() if len(token) > 2)
    return tokens


def _similar_cases(
    cases: list[dict[str, Any]],
    services: list[str],
    signatures: list[str],
    limit: int = 3,
) -> list[dict[str, Any]]:
    tokens = _tokenize_signatures(signatures)
    scored: list[tuple[float, dict[str, Any]]] = []
    for case in cases:
        service_hits = len(set(case.get("services", [])) & set(services))
        text = " ".join([case.get("title", ""), case.get("root_cause", ""), *case.get("tags", [])]).lower()
        token_hits = sum(token in text for token in tokens)
        score = (service_hits * 0.6) + (token_hits * 0.1)
        if score > 0:
            enriched = dict(case)
            enriched["retrieval_score"] = round(score, 3)
            enriched["matched_services"] = sorted(set(case.get("services", [])) & set(services))
            scored.append((score, enriched))
    return [case for _, case in sorted(scored, key=lambda row: (-row[0], row[1].get("case_id", "")))[:limit]]


def collect_evidence(
    alert: dict[str, Any],
    data_dir: Path,
    adapters: dict[str, JsonEvidenceAdapter[Any]] | None = None,
) -> dict[str, Any]:
    """Collect evidence without allowing one unavailable source to stop RCA."""

    normalized_alert = validate_alert(alert)
    windows = derive_windows(normalized_alert)
    active_adapters = adapters or build_local_adapters(data_dir)
    loaded = {name: adapter.load() for name, adapter in active_adapters.items()}
    source_status = {name: result.audit() for name, result in loaded.items()}

    topology_records = loaded["topology"].data if isinstance(loaded["topology"].data, dict) else {}
    graph = ServiceGraph.from_records(topology_records)
    metrics = loaded["metrics"].data if isinstance(loaded["metrics"].data, dict) else {}
    propagation = analyze_propagation(normalized_alert["service"], topology_records, metrics)
    services = [normalized_alert["service"], *propagation["downstream_chain"]]
    observed_at = normalized_alert["starts_at"]
    items: list[dict[str, Any]] = []

    for service in services:
        summary = metrics.get(service, {})
        signals = metric_signals(summary)
        status = "ok" if summary else "empty"
        items.append(
            _item(
                f"metric:{service}", "metric", service, observed_at,
                f"metrics signals: {', '.join(signals)}",
                {"summary": summary, "signals": signals}, status=status,
            )
        )

    logs = loaded["logs"].data if isinstance(loaded["logs"].data, list) else []
    for service in services:
        for position, error in enumerate(_top_errors(logs, service, **windows["logs"]), start=1):
            items.append(
                _item(
                    f"log:{service}:{position}", "log", service, error["last_seen"],
                    f"{error['error_signature']} occurred {error['count']} time(s)", error,
                )
            )

    deployments = loaded["deployments"].data if isinstance(loaded["deployments"].data, list) else []
    for service in services:
        recent = _recent_deployments(
            deployments, service, alert_time=normalized_alert["starts_at"], **windows["deployments"]
        )
        for position, deployment in enumerate(recent, start=1):
            items.append(
                _item(
                    f"deployment:{service}:{position}", "deployment", service,
                    deployment["deploy_end_time"],
                    f"{deployment['version']} finished {deployment['minutes_before_alert']} minute(s) before alert",
                    deployment,
                )
            )

    for position, dependency in enumerate(propagation["propagation_candidates"], start=1):
        items.append(
            _item(
                f"topology:{position}", "topology", dependency["service"], observed_at,
                f"downstream propagation candidate weight={dependency['weight']}", dependency,
            )
        )

    traces = loaded["traces"].data if isinstance(loaded["traces"].data, list) else []
    for position, trace in enumerate(
        _matching_traces(traces, set(services), **windows["traces"]), start=1
    ):
        trace_service = trace.get("service") or (trace.get("services") or [normalized_alert["service"]])[-1]
        timestamp = trace.get("timestamp") or trace.get("start_time") or observed_at
        items.append(
            _item(
                f"trace:{position}", "trace", trace_service, timestamp,
                f"trace {trace.get('trace_id', position)} duration={trace.get('duration_seconds', 'unknown')}s",
                trace,
            )
        )

    signatures = [item["details"]["error_signature"] for item in items if item["source"] == "log"]
    cases = loaded["history"].data if isinstance(loaded["history"].data, list) else []
    for case in _similar_cases(cases, services, signatures):
        items.append(
            _item(
                f"history:{case['case_id']}", "history", ",".join(case.get("services", [])) or "unknown",
                observed_at, f"similar historical case: {case['title']}", case,
            )
        )

    item_ids = [item["id"] for item in items]
    if len(item_ids) != len(set(item_ids)):
        raise ValueError("evidence collector produced duplicate evidence IDs")
    return {
        "alert": normalized_alert,
        "windows": windows,
        "source_status": source_status,
        "topology": {
            "service": normalized_alert["service"],
            "downstream_chain": propagation["downstream_chain"],
            "upstream_callers": graph.direct_upstream(normalized_alert["service"]),
            "propagation_candidates": propagation["propagation_candidates"],
        },
        "observed_services": services,
        "items": items,
    }
