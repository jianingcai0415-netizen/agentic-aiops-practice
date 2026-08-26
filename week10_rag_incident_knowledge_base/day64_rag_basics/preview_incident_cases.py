import json
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
INCIDENTS_DIR = BASE_DIR / "incidents"


def parse_scalar(value: str) -> Any:
    value = value.strip()

    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [item.strip() for item in inner.split(",")]

    return value


def parse_frontmatter(text: str) -> dict[str, Any]:  # Markdown转为python字典
    lines = text.splitlines()

    if not lines or lines[0].strip() != "---":
        return {}

    metadata: dict[str, Any] = {}

    for line in lines[1:]:
        if line.strip() == "---":
            break

        if (
            ":" not in line
        ):  # 如果某一行没有冒号（比如空行、纯注释、或者格式错乱的行），直接跳过，不报错
            continue

        key, value = line.split(":", 1)
        metadata[key.strip()] = parse_scalar(value)

    return metadata


def load_incident(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    metadata = parse_frontmatter(text)

    return {
        "file": path.name,
        "incident_id": metadata.get("incident_id"),
        "title": metadata.get("title"),
        "services": metadata.get("services", []),
        "tags": metadata.get("tags", []),
        "severity": metadata.get("severity"),
        "char_count": len(text),
    }


def load_incidents() -> list[dict[str, Any]]:
    return [load_incident(path) for path in sorted(INCIDENTS_DIR.glob("*.md"))]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        # hasattr 用来判断对象是否有某个属性或方法
        # sys.stdout 是 Python 用来向控制台（终端、命令行窗口）打印普通内容（如 print()）的一个文件对象。
        sys.stdout.reconfigure(
            encoding="utf-8"
        )  # 把当前终端标准输出的编码，强行改成 UTF-8

    incidents = load_incidents()

    result = {
        "incident_count": len(incidents),
        "incidents": incidents,
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
