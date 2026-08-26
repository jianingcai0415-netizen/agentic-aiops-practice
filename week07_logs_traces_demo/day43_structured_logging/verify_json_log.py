import json
import sys
from pathlib import Path

# sys：用于读取命令行参数（sys.argv），以便用户指定要检查的文件


def verify_jsonl(log_path: Path) -> None:
    if not log_path.exists():
        print(f"Log file not found: {log_path}")
        return

    total = 0
    first_record = None

    with log_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(
                    line
                )  # json.loads(line)：尝试将这一行文本解析为 Python 对象
            except json.JSONDecodeError as exc:
                print(f"Invalid JSON at line {line_number}: {exc}")
                return

            if first_record is None:
                first_record = record

            total += 1

    print(f"Parsed log lines: {total}")

    if first_record is None:
        print("No log records found.")
        return

    print("First record is a Python dict:")
    print(type(first_record))
    print("Available fields:")
    print(sorted(first_record.keys()))
    print("Example trace_id:")
    print(first_record.get("trace_id"))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logs/service_a.jsonl")
    # sys.argv 是 Python 获取命令行参数的列表,sys.argv[0]：永远是当前脚本的文件名,sys.argv[1]：用户在命令行输入的第一个参数
    verify_jsonl(path)
