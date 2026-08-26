import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Python 类型提示（Type Hints）的一种。Any 表示“可以是任意类型”（字符串、数字、字典、None，什么都行）。
# argparse 能自动生成 --help 帮助文档，还能自动校验参数类型（比如 --limit 必须是整数）

DEFAULT_LOG_DIR = Path(__file__).parent.parent / "day43_structured_logging" / "logs"


def parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None

    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)

    if parsed.tzinfo is None:  # tzinfo 是 datetime 对象的一个属性，用来存储时区信息
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )  # 强行给它贴上 UTC 时区标签 ，Python 不允许“有时区的时间”和“无时区的时间”直接比较大小

    return parsed


def parse_record_time(record: dict[str, Any]) -> datetime | None:
    timestamp = record.get("timestamp")
    if not timestamp:
        return None

    try:
        return parse_time(timestamp)
    except ValueError:
        return None


def load_jsonl_logs(log_dir: Path) -> list[dict[str, Any]]:
    records = []

    if not log_dir.exists():
        raise FileNotFoundError(
            f"Log directory not found: {log_dir}"
        )  # FileNotFoundError：一个内置异常类，专门用于表示“文件或目录找不到”的错误

    for log_file in sorted(log_dir.glob("*.jsonl")):
        # glob 方法用于查找符合特定规则的文件路径名(知道目录和模式)，返回一个生成器对象（）生成器对象不会立马把所有文件抓取出来
        # sorted() 函数将这些路径按字母顺序排序。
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


def match_time_window(
    record: dict[str, Any],
    start_time: datetime | None,
    end_time: datetime | None,
) -> bool:
    record_time = parse_record_time(record)

    if record_time is None:
        return False

    if start_time is not None and record_time < start_time:
        return False

    if end_time is not None and record_time > end_time:  # noqa: SIM103
        return False

    return True


def match_keyword(record: dict[str, Any], keyword: str | None) -> bool:
    if not keyword:
        return True

    text = json.dumps(record, ensure_ascii=False).lower()
    return keyword.lower() in text


def query_logs(
    log_dir: Path,
    service: str | None = None,
    level: str | None = None,
    event: str | None = None,
    trace_id: str | None = None,
    request_id: str | None = None,
    keyword: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    records = load_jsonl_logs(log_dir)
    matched = []

    for record in records:
        if service and record.get("service") != service:
            continue

        if level and record.get("level") != level.upper():
            continue

        if event and record.get("event") != event:
            continue

        if trace_id and record.get("trace_id") != trace_id:
            continue

        if request_id and record.get("request_id") != request_id:
            continue

        if start_time or end_time:  # noqa: SIM102
            if not match_time_window(record, start_time, end_time):
                continue

        if not match_keyword(record, keyword):
            continue

        matched.append(record)

    matched.sort(key=lambda item: item.get("timestamp", ""))

    if limit > 0:
        return matched[:limit]

    return matched


def shorten(value: Any, max_length: int = 36) -> str:
    if value is None:
        return "-"

    text = str(value)

    if len(text) <= max_length:
        return text

    return text[: max_length - 3] + "..."


def print_table(records: list[dict[str, Any]]) -> None:
    if not records:
        print("No matched logs.")
        return

    headers = [
        "time",
        "level",
        "service",
        "event",
        "endpoint",
        "status",
        "ms",
        "trace_id",
    ]

    print(" | ".join(headers))
    print("-" * 120)

    for record in records:
        row = [
            shorten(record.get("timestamp"), 24),
            shorten(record.get("level"), 5),
            shorten(record.get("service"), 9),
            shorten(record.get("event"), 26),
            shorten(record.get("endpoint"), 18),
            shorten(record.get("status_code"), 6),
            shorten(record.get("duration_ms"), 8),
            shorten(record.get("trace_id"), 24),
        ]
        print(" | ".join(row))


def print_json(records: list[dict[str, Any]]) -> None:
    print(json.dumps(records, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Query structured JSONL logs from Day 43 services."
    )

    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help="Directory containing service_a.jsonl and service_b.jsonl.",
    )

    parser.add_argument("--service", help="Filter by service name, such as service_a.")
    parser.add_argument("--level", help="Filter by log level, such as INFO or ERROR.")
    parser.add_argument("--event", help="Filter by event name.")
    parser.add_argument("--trace-id", help="Filter by trace_id.")
    parser.add_argument("--request-id", help="Filter by request_id.")
    parser.add_argument("--keyword", help="Full-text keyword search over JSON record.")
    parser.add_argument("--start-time", help="Start time, ISO format.")
    parser.add_argument("--end-time", help="End time, ISO format.")
    # 这些参数没有指定 type。因此 argparse 默认把它们当作字符串（type=str）

    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum matched records to print. Use 0 for no limit.",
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

    records = query_logs(
        log_dir=args.log_dir,
        service=args.service,
        level=args.level,
        event=args.event,
        trace_id=args.trace_id,
        request_id=args.request_id,
        keyword=args.keyword,
        start_time=start_time,
        end_time=end_time,
        limit=args.limit,
    )

    if args.format == "json":
        print_json(records)
    else:
        print_table(records)


if __name__ == "__main__":
    main()
