import argparse
import json
from pathlib import Path
from typing import Any

LOG_DIR = Path(__file__).parent / "logs"


def load_logs(log_dir: Path) -> list[dict[str, Any]]:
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


def query_by_trace_id(trace_id: str, log_dir: Path = LOG_DIR) -> list[dict[str, Any]]:
    records = load_logs(log_dir)
    matched = [record for record in records if record.get("trace_id") == trace_id]

    return sorted(matched, key=lambda item: item.get("timestamp", ""))


def print_trace_logs(records: list[dict[str, Any]]) -> None:
    if not records:
        print("No logs found for this trace_id.")
        return

    print("time | service | event | span_id | message")
    print("-" * 120)

    for record in records:
        print(
            " | ".join(
                [
                    str(record.get("timestamp", "-"))[:26],
                    str(record.get("service", "-")),
                    str(record.get("event", "-")),
                    str(record.get("span_id", "-")),
                    str(record.get("message", "-")),
                ]
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Query Day47 JSON logs by trace_id.")
    parser.add_argument("--trace-id", required=True)
    args = parser.parse_args()

    records = query_by_trace_id(args.trace_id)
    print_trace_logs(records)


if __name__ == "__main__":
    main()
