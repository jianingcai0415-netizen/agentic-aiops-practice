import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# defaultdict 会自动给不存在的键（Key）赋初始值的字典
BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent
PROJECT_DIR = WEEK_DIR.parent

DEFAULT_ALERT = BASE_DIR / "day55_alert.json"
DEFAULT_LOG_DIR = (
    PROJECT_DIR / "week07_logs_traces_demo" / "day47_trace_log_correlation" / "logs"
)
DEFAULT_OUTPUT = BASE_DIR / "compressed_log_evidence.json"


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl_logs(log_dir: Path) -> list[dict[str, Any]]:
    records = []
    for log_file in sorted(log_dir.glob("*.jsonl")):
        with log_file.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                record["_source_file"] = log_file.name
                record["_line_number"] = line_number
                records.append(record)
    return records


def record_time(record: dict[str, Any]) -> datetime | None:
    try:
        return parse_time(record.get("timestamp"))
    except ValueError:
        return None


def is_in_window(record: dict[str, Any], start: datetime, end: datetime) -> bool:
    ts = record_time(record)
    return ts is not None and start <= ts <= end


def is_error_log(record: dict[str, Any]) -> bool:
    level = str(record.get("level", "")).upper()
    status_code = record.get("status_code")
    event = str(record.get("event", "")).lower()
    message = str(record.get("message", "")).lower()

    if level == "ERROR":
        return True
    if isinstance(status_code, int) and status_code >= 500:
        return True
    if "failed" in event or "timeout" in message:  # noqa: SIM103
        return True
    return False


def is_root_cause_candidate(record: dict[str, Any]) -> bool:
    event = str(record.get("event", "")).lower()
    message = str(record.get("error_message") or record.get("message") or "").lower()

    # 这类日志只是 Service A 观察到下游返回 500，不是根因日志。
    if (
        "completed" in event
        and not record.get("error_type")
        and not record.get("error_message")
    ):
        return False

    if record.get("error_type") or record.get("error_message"):
        return True

    root_words = [
        "failed",
        "failure",
        "timeout",
        "exception",
        "unavailable",
        "refused",
        "lost",
    ]
    return any(word in event or word in message for word in root_words)


def normalize_message(text: str) -> str:
    text = text.strip()
    text = re.sub(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        "<uuid>",
        text,
    )
    text = re.sub(r"\b\d+\b", "<num>", text)
    text = re.sub(r"\?.*?(?=\s|$)", "?<query>", text)
    text = re.sub(r"\s+", " ", text)
    return text[:160]


def extract_signature(record: dict[str, Any]) -> str:
    service = record.get("service", "unknown_service")
    event = record.get("event", "unknown_event")
    message = record.get("error_message") or record.get("message") or ""
    status_code = record.get("status_code")

    if message:
        return f"{service}:{event}:{normalize_message(str(message))}"
    if isinstance(status_code, int) and status_code >= 500:
        return f"{service}:{event}:http_{status_code}"
    return f"{service}:{event}:unknown_error"


def root_signal_score(record: dict[str, Any]) -> int:
    score = 0
    event = str(record.get("event", "")).lower()
    message = str(record.get("error_message") or record.get("message") or "").lower()

    if record.get("error_type"):
        score += 2
    if record.get("error_message"):
        score += 3
    if "failed" in event:
        score += 1
    if "timeout" in event or "timeout" in message:
        score += 2
    if record.get("service") == "service_b":
        score += 1

    return score


def aggregate_top_errors(
    records: list[dict[str, Any]], top_n: int
) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "count": 0,
            "last_seen": None,
            "services": set(),
            "events": set(),
            "example_trace_id": None,
            "example_message": None,
            "example_source": None,
            "root_signal_score": 0,
        }
    )

    for record in records:
        signature = extract_signature(record)
        bucket = buckets[signature]
        bucket["count"] += 1
        bucket["services"].add(record.get("service", "unknown_service"))
        bucket["events"].add(record.get("event", "unknown_event"))
        bucket["root_signal_score"] = max(
            bucket["root_signal_score"],
            root_signal_score(record),
        )

        ts = record_time(record)
        if bucket["last_seen"] is None or (ts is not None and ts > bucket["last_seen"]):
            bucket["last_seen"] = ts
            bucket["example_trace_id"] = record.get("trace_id")
            bucket["example_message"] = record.get("error_message") or record.get(
                "message"
            )
            bucket["example_source"] = (
                f'{record.get("_source_file")}:{record.get("_line_number")}'
            )

    rows = []
    for index, (signature, bucket) in enumerate(buckets.items(), start=1):
        rows.append(
            {
                "evidence_id": f"log_top_{index}",
                "error_signature": signature,
                "count": bucket["count"],
                "last_seen": (
                    bucket["last_seen"].isoformat() if bucket["last_seen"] else None
                ),
                "services": sorted(bucket["services"]),
                "events": sorted(bucket["events"]),
                "example_trace_id": bucket["example_trace_id"],
                "example_message": bucket["example_message"],
                "example_source": bucket["example_source"],
                "root_signal_score": bucket["root_signal_score"],
            }
        )

    rows.sort(
        key=lambda item: (
            item["count"],
            item["root_signal_score"],
            item["last_seen"] or "",
        ),
        reverse=True,
    )
    top_rows = rows[:top_n]

    for index, row in enumerate(top_rows, start=1):
        row["evidence_id"] = f"log_top_{index}"

    return top_rows


def log_time_range(records: list[dict[str, Any]]) -> dict[str, str | None]:
    timestamps = [record_time(record) for record in records]
    timestamps = [timestamp for timestamp in timestamps if timestamp is not None]

    if not timestamps:
        return {"earliest": None, "latest": None}

    return {
        "earliest": min(timestamps).isoformat(),
        "latest": max(timestamps).isoformat(),
    }


def nearest_timestamp(
    records: list[dict[str, Any]], target_time: datetime
) -> datetime | None:
    best_timestamp = None
    best_distance = None

    for record in records:
        timestamp = record_time(record)
        if timestamp is None:
            continue

        distance = abs((timestamp - target_time).total_seconds())
        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_timestamp = timestamp

    return best_timestamp


def build_compressed_context(
    alert: dict[str, Any],
    records: list[dict[str, Any]],
    minutes_before: int,
    minutes_after: int,
    top_n: int,
) -> dict[str, Any]:
    alert_time = parse_time(alert.get("starts_at")) or datetime.now(timezone.utc)
    start = alert_time - timedelta(minutes=minutes_before)
    end = alert_time + timedelta(minutes=minutes_after)

    scoped = [record for record in records if is_in_window(record, start, end)]
    error_logs = [record for record in scoped if is_error_log(record)]
    window_scoped = scoped
    window_error_logs = error_logs
    scope_mode = "alert_time_window"
    fallback_reason = None
    time_alignment_warning = None

    related_trace_id = None
    diagnosis_hints = alert.get("diagnosis_hints")
    if isinstance(diagnosis_hints, dict):
        related_trace_id = diagnosis_hints.get("related_trace_id")

    if not error_logs and related_trace_id:
        trace_records = [
            record for record in records if record.get("trace_id") == related_trace_id
        ]
        trace_errors = [record for record in trace_records if is_error_log(record)]
        if trace_errors:
            scoped = trace_records
            error_logs = trace_errors
            scope_mode = "related_trace_id"
            fallback_reason = (
                "No error logs matched the alert time window; used "
                "alert.diagnosis_hints.related_trace_id."
            )

    if not error_logs:
        all_errors = [record for record in records if is_error_log(record)]
        if all_errors:
            nearest_error_at = nearest_timestamp(all_errors, alert_time)
            if nearest_error_at is not None:
                fallback_start = nearest_error_at - timedelta(minutes=minutes_before)
                fallback_end = nearest_error_at + timedelta(minutes=minutes_after)
                scoped = [
                    record
                    for record in records
                    if is_in_window(record, fallback_start, fallback_end)
                ]
                error_logs = [record for record in scoped if is_error_log(record)]
            else:
                scoped = records
                error_logs = all_errors

            scope_mode = "nearest_error_window_demo_fallback"
            fallback_reason = (
                "No local demo logs matched the alert time window or related_trace_id. "
                "Used the nearest available error-log timestamp as a demo fallback."
            )
            time_alignment_warning = {
                "message": "Alert starts_at is outside the available local log window.",
                "alert_time": alert_time.isoformat(),
                "nearest_error_time": (
                    nearest_error_at.isoformat() if nearest_error_at else None
                ),
            }

    root_candidates = [
        record for record in error_logs if is_root_cause_candidate(record)
    ]
    aggregation_input = root_candidates if root_candidates else error_logs
    top_errors = aggregate_top_errors(aggregation_input, top_n)

    result = {
        "compression_strategy": "time_window + error_filter + top_n_signature_aggregation",
        "alert_service": alert.get("service"),
        "scope_mode": scope_mode,
        "fallback_used": scope_mode != "alert_time_window",
        "fallback_reason": fallback_reason,
        "related_trace_id": related_trace_id,
        "available_log_time_range": log_time_range(records),
        "time_window": {
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        "raw_log_count_in_window": len(window_scoped),
        "error_log_count_in_window": len(window_error_logs),
        "raw_log_count_in_scope": len(scoped),
        "error_log_count_in_scope": len(error_logs),
        "root_candidate_count_in_scope": len(root_candidates),
        "top_errors": top_errors,
        "grounding_rule": (
            "LLM must cite evidence_id and example_message from top_errors. "
            "If top_errors is empty, output evidence_insufficient."
        ),
    }

    if time_alignment_warning is not None:
        result["time_alignment_warning"] = time_alignment_warning

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compress structured logs into Top N LLM evidence."
    )
    parser.add_argument("--alert", type=Path, default=DEFAULT_ALERT)
    parser.add_argument("--log-dir", type=Path, default=DEFAULT_LOG_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--minutes-before", type=int, default=5)
    parser.add_argument("--minutes-after", type=int, default=5)
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()

    alert = load_json(args.alert)
    records = load_jsonl_logs(args.log_dir)
    compressed = build_compressed_context(
        alert=alert,
        records=records,
        minutes_before=args.minutes_before,
        minutes_after=args.minutes_after,
        top_n=args.top,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(compressed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Compressed log evidence saved to: {args.output}")


if __name__ == "__main__":
    main()
