import argparse
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LOG_FILE = BASE_DIR / "logs_samples.jsonl"

MAX_WINDOW_MINUTES = 60
DEFAULT_TOP_N = 3


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line_no, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                records.append(
                    {
                        "timestamp": None,
                        "service": "unknown",
                        "level": "ERROR",
                        "event": "invalid_json_log",
                        "message": f"Invalid JSON log at line {line_no}",
                        "raw_line": line,
                    }
                )

    return records


def normalize_signature(record: dict[str, Any]) -> str:
    if record.get("error_signature"):
        return str(record["error_signature"])

    service = str(record.get("service", "unknown"))
    event = str(record.get("event", "unknown_event"))
    message = str(record.get("message", ""))

    message = re.sub(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        "<uuid>",
        message,
    )
    message = re.sub(r"trace-[0-9A-Za-z_-]+", "trace-<id>", message)
    message = re.sub(r"\d+", "<num>", message)

    return f"{service}:{event}:{message}"


def record_matches_keyword(record: dict[str, Any], keyword: str | None) -> bool:
    if not keyword:
        return True

    keyword_lower = keyword.lower()
    searchable_text = json.dumps(record, ensure_ascii=False).lower()
    return keyword_lower in searchable_text


def filter_logs(
    records: list[dict[str, Any]],
    service: str,
    start_time: datetime,
    end_time: datetime,
    keyword: str | None,
    level: str,
) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []

    for record in records:
        raw_timestamp = record.get("timestamp")
        if not raw_timestamp:
            continue

        try:
            record_time = parse_time(str(raw_timestamp))
        except ValueError:
            continue

        service_matched = service == "all" or record.get("service") == service
        time_matched = start_time <= record_time <= end_time
        level_matched = str(record.get("level", "")).upper() == level.upper()
        keyword_matched = record_matches_keyword(record, keyword)

        if service_matched and time_matched and level_matched and keyword_matched:
            matched.append(record)

    return matched


def aggregate_top_errors(
    records: list[dict[str, Any]],
    top_n: int,
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "count": 0,
            "last_seen": None,
            "services": set(),
            "trace_ids": set(),
            "sample": None,
        }
    )

    for record in records:
        signature = normalize_signature(record)
        bucket = grouped[signature]

        bucket["count"] += 1
        bucket["services"].add(record.get("service", "unknown"))

        if record.get("trace_id"):
            bucket["trace_ids"].add(record["trace_id"])

        timestamp = record.get("timestamp")
        if bucket["last_seen"] is None or str(timestamp) > str(bucket["last_seen"]):
            bucket["last_seen"] = timestamp

        if bucket["sample"] is None:
            bucket["sample"] = record

    ranked = sorted(
        grouped.items(),
        key=lambda item: item[1]["count"],
        reverse=True,
    )

    top_errors: list[dict[str, Any]] = []

    for index, (signature, data) in enumerate(ranked[:top_n], start=1):
        top_errors.append(
            {
                "rank": index,
                "error_signature": signature,
                "count": data["count"],
                "last_seen": data["last_seen"],
                "services": sorted(data["services"]),
                "trace_ids": sorted(data["trace_ids"])[:5],
                "sample_log": data["sample"],
            }
        )

    return top_errors


def build_next_recommended_tools(top_errors: list[dict[str, Any]]) -> list[str]:
    if not top_errors:
        return ["expand_time_window", "query_metrics"]

    tools = ["query_metrics"]

    first_sample = top_errors[0].get("sample_log") or {}
    if first_sample.get("trace_id"):
        tools.append("search_error_logs_by_trace_id")

    tools.append("query_deployments")
    return tools


def query_logs(
    service: str,
    start: str,
    end: str,
    keyword: str | None = None,
    level: str = "ERROR",
    top_n: int = DEFAULT_TOP_N,
    log_file: Path = DEFAULT_LOG_FILE,
) -> dict[str, Any]:
    try:
        start_time = parse_time(start)
        end_time = parse_time(end)
    except ValueError as exc:
        return {
            "tool_name": "query_logs",
            "status": "error",
            "error_type": "invalid_time_format",
            "message": str(exc),
            "hint": "Use ISO 8601 time, for example 2026-08-22T10:00:00+08:00.",
        }

    if end_time < start_time:
        return {
            "tool_name": "query_logs",
            "status": "error",
            "error_type": "invalid_time_window",
            "message": "end must be greater than or equal to start.",
        }

    window_minutes = (end_time - start_time).total_seconds() / 60
    if window_minutes > MAX_WINDOW_MINUTES:
        return {
            "tool_name": "query_logs",
            "status": "error",
            "error_type": "time_window_too_large",
            "message": f"Query window is {window_minutes:.1f} minutes, max is {MAX_WINDOW_MINUTES} minutes.",
            "hint": "Shrink start/end time window before calling this tool again.",
        }

    if not log_file.exists():
        return {
            "tool_name": "query_logs",
            "status": "error",
            "error_type": "log_file_not_found",
            "message": f"Log file not found: {log_file}",
        }

    records = load_jsonl(log_file)
    matched = filter_logs(
        records=records,
        service=service,
        start_time=start_time,
        end_time=end_time,
        keyword=keyword,
        level=level,
    )
    top_errors = aggregate_top_errors(matched, top_n=top_n)

    status = "ok" if matched else "no_data"

    return {
        "tool_name": "query_logs",
        "status": status,
        "service": service,
        "time_window": {
            "start": start,
            "end": end,
            "window_minutes": round(window_minutes, 2),
        },
        "filters": {
            "level": level,
            "keyword": keyword,
            "top_n": top_n,
        },
        "matched_count": len(matched),
        "top_errors": top_errors,
        "next_recommended_tools": build_next_recommended_tools(top_errors),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query structured logs for AIOps Agent."
    )
    parser.add_argument(
        "--service",
        required=True,
        help="Service name, or all for cross-service search.",
    )
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--keyword", default=None)
    parser.add_argument("--level", default="ERROR")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP_N)
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG_FILE)

    args = parser.parse_args()

    result = query_logs(
        service=args.service,
        start=args.start,
        end=args.end,
        keyword=args.keyword,
        level=args.level,
        top_n=args.top,
        log_file=args.log_file,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
