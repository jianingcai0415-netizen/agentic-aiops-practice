import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# re 是 Python 的正则表达式（Regular Expression）标准库，通过定义模式（Pattern）来匹配复杂的文本规则。
# defaultdict 是 Python 内置 dict（字典）的一个子类，位于 collections 模块中
# 普通字典在访问不存在的键时会直接抛出 KeyError 异常，程序会崩溃。defaultdict 允许你在创建它时指定一个工厂函数（Factory Function），
# 当访问缺失的键时，它会自动调用这个工厂函数生成一个默认值并存入，而不会报错
DEFAULT_LOG_DIR = Path(__file__).parent.parent / "day43_structured_logging" / "logs"


def parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None

    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed


def record_time(record: dict[str, Any]) -> datetime | None:
    timestamp = record.get("timestamp")
    if not timestamp:
        return None

    try:
        return parse_time(timestamp)
    except ValueError:
        return None


def load_jsonl_logs(log_dir: Path) -> list[dict[str, Any]]:
    if not log_dir.exists():
        raise FileNotFoundError(f"Log directory not found: {log_dir}")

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

                record["_log_file"] = log_file.name
                record["_line_number"] = line_number
                records.append(record)

    return records


def is_in_time_window(
    record: dict[str, Any],
    start_time: datetime | None,
    end_time: datetime | None,
) -> bool:
    if start_time is None and end_time is None:
        return True

    ts = record_time(record)
    if ts is None:
        return False

    if start_time is not None and ts < start_time:
        return False

    if end_time is not None and ts > end_time:  # noqa: SIM103
        return False

    return True


def match_keyword(record: dict[str, Any], keyword: str | None) -> bool:
    if not keyword:
        return True

    text = json.dumps(record, ensure_ascii=False).lower()
    return keyword.lower() in text


def is_error_record(record: dict[str, Any]) -> bool:
    level = str(record.get("level", "")).upper()
    status_code = record.get("status_code")

    if level == "ERROR":
        return True

    if isinstance(status_code, int) and status_code >= 500:  # noqa: SIM103
        # isinstance(object, classinfo)：做类型检查
        return True

    return False


def normalize_error_message(message: str) -> str:
    if not message:
        return ""

    text = message.strip()

    # 去掉 UUID，避免同一种错误因为 trace_id/request_id 不同而被拆成很多类。
    # re.sub(pattern, repl, string),\b：单词边界,[0-9a-fA-F]{8}：匹配 8 个十六进制字符
    # {8}-{4}-{4}-{4}-{12}：分别匹配 8-4-4-4-12 的十六进制组合
    text = re.sub(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        "<uuid>",
        text,
    )

    # 去掉 URL query 参数，避免 item_id 等变量干扰错误聚合。
    # r 是 Raw String（原始字符串），有 r 的原始字符串：反斜杠 \ 就是反斜杠本身,没 r 的普通字符串：反斜杠 \ 是“转义符”
    text = re.sub(r"\?.*?(?=\s|$)", "?<query>", text)

    # 去掉连续数字，避免端口号、状态码、毫秒值导致签名过细。\d+：匹配 1 个或多个数字
    text = re.sub(r"\b\d+\b", "<num>", text)

    # 压缩多余空格。\s+ 匹配 1 个以上的空白字符
    text = re.sub(r"\s+", " ", text)

    return text[:120]


def extract_error_signature(record: dict[str, Any]) -> str:
    service = record.get("service", "unknown_service")
    event = record.get("event", "unknown_event")
    error_type = record.get("error_type")
    error_message = record.get("error_message") or ""
    status_code = record.get("status_code")

    if error_type:
        normalized_message = normalize_error_message(str(error_message))
        if normalized_message:
            return f"{error_type}: {normalized_message}"
        return str(error_type)

    if isinstance(status_code, int) and status_code >= 500:
        return f"http_{status_code}:{service}:{event}"

    normalized_message = normalize_error_message(str(error_message))
    if normalized_message:
        return f"{service}:{event}:{normalized_message}"

    return f"{service}:{event}:unknown_error"


def filter_records(
    records: list[dict[str, Any]],
    service: str | None,
    start_time: datetime | None,
    end_time: datetime | None,
    keyword: str | None,
) -> list[dict[str, Any]]:
    matched = []

    for record in records:
        if service and record.get("service") != service:
            continue

        if not is_in_time_window(record, start_time, end_time):
            continue

        if not match_keyword(record, keyword):
            continue

        matched.append(record)

    return matched


def aggregate_errors(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "error_signature": "",
            "count": 0,
            "last_seen": None,
            "services": set(),
            "events": set(),
            "example_trace_id": None,
            "example_message": None,
            "example_log_file": None,
            "example_line_number": None,
        }
    )

    for record in records:
        if not is_error_record(record):
            continue

        signature = extract_error_signature(record)
        bucket = buckets[signature]

        bucket["error_signature"] = signature
        bucket["count"] += 1
        bucket["services"].add(record.get("service", "unknown_service"))
        bucket["events"].add(record.get("event", "unknown_event"))

        ts = record_time(record)
        if ts is not None:
            last_seen = bucket["last_seen"]
            if last_seen is None or ts > last_seen:
                bucket["last_seen"] = ts
                bucket["example_trace_id"] = record.get("trace_id")
                bucket["example_message"] = record.get("error_message")
                bucket["example_log_file"] = record.get("_log_file")
                bucket["example_line_number"] = record.get("_line_number")

    result = []

    for bucket in buckets.values():
        item = dict(bucket)
        item["services"] = sorted(item["services"])
        item["events"] = sorted(item["events"])

        if item["last_seen"] is not None:
            item["last_seen"] = item["last_seen"].isoformat()

        result.append(item)

    result.sort(
        key=lambda item: (
            item["count"],
            item["last_seen"] or "",
        ),
        reverse=True,
    )

    return result


def shorten(value: Any, max_length: int = 42) -> str:
    if value is None:
        return "-"

    text = str(value)

    if len(text) <= max_length:
        return text

    return text[: max_length - 3] + "..."


def print_table(rows: list[dict[str, Any]], total_logs: int, total_errors: int) -> None:
    error_ratio = (total_errors / total_logs * 100) if total_logs else 0

    print(f"Total logs in scope: {total_logs}")
    print(f"Error logs in scope: {total_errors}")
    print(f"Error ratio: {error_ratio:.2f}%")
    print()

    if not rows:
        print("No error logs matched.")
        return

    print("rank | count | last_seen | services | events | signature | example_trace_id")
    print("-" * 140)

    for index, row in enumerate(rows, start=1):
        print(
            " | ".join(
                [
                    str(index),
                    str(row["count"]),
                    shorten(row["last_seen"], 24),
                    shorten(",".join(row["services"]), 18),
                    shorten(",".join(row["events"]), 26),
                    shorten(row["error_signature"], 46),
                    shorten(row["example_trace_id"], 24),
                ]
            )
        )


def print_json(rows: list[dict[str, Any]], total_logs: int, total_errors: int) -> None:
    payload = {
        "total_logs_in_scope": total_logs,
        "error_logs_in_scope": total_errors,
        "error_ratio": (total_errors / total_logs) if total_logs else 0,
        "top_errors": rows,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Aggregate structured JSONL error logs into Top N error signatures."
    )

    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help="Directory containing service_a.jsonl and service_b.jsonl.",
    )
    parser.add_argument("--service", help="Filter by service name, such as service_a.")
    parser.add_argument("--keyword", help="Keyword filter before aggregation.")
    parser.add_argument("--start-time", help="Start time, ISO format.")
    parser.add_argument("--end-time", help="End time, ISO format.")
    parser.add_argument(
        "--since-minutes",
        type=int,
        help="Only aggregate logs from the last N minutes.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Show top N error signatures.",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="Output format.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    start_time = parse_time(args.start_time)
    end_time = parse_time(args.end_time)

    if args.since_minutes is not None:
        start_time = datetime.now(timezone.utc) - timedelta(minutes=args.since_minutes)

    records = load_jsonl_logs(args.log_dir)

    scoped_records = filter_records(
        records=records,
        service=args.service,
        start_time=start_time,
        end_time=end_time,
        keyword=args.keyword,
    )

    error_rows = aggregate_errors(scoped_records)
    top_rows = error_rows[: args.top] if args.top > 0 else error_rows

    total_logs = len(scoped_records)
    total_errors = sum(1 for record in scoped_records if is_error_record(record))

    if args.format == "json":
        print_json(top_rows, total_logs, total_errors)
    else:
        print_table(top_rows, total_logs, total_errors)


if __name__ == "__main__":
    main()
