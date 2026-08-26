import json
import re
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SOURCE_INCIDENTS_DIR = BASE_DIR.parent / "day65_incident_template" / "incidents"
OUTPUT_PATH = BASE_DIR / "incident_chunks.json"

SKIP_FILES = {"incident_template.md"}


def parse_value(value: str) -> Any:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [] if not inner else [item.strip() for item in inner.split(",")]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    metadata: dict[str, Any] = {}
    end_index = 0

    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_index = index
            break
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = parse_value(value)

    body = "\n".join(lines[end_index + 1 :]).strip()
    return metadata, body


# 把一个 Markdown 正文（通常是去掉 Frontmatter 之后的纯正文部分），按照二级标题（##）切分成一段段的“区块"
def split_markdown_sections(body: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^##\s+(.+)$", body, flags=re.MULTILINE))
    # re.finditer：在 body 里找所有符合条件的匹配项，返回一个迭代器，转为 list 方便索引
    # flags=re.MULTILINE如果不加这个参数，^ 和 $ 只能匹配整个字符串的开头和结尾。
    # 加上它，^ 和 $ 才能匹配每一行的开头和结尾，从而精准找到每一个 ## 标题

    if not matches:
        return [("Full Document", body)]

    sections: list[tuple[str, str]] = []

    for index, match in enumerate(matches):
        section_name = match.group(1).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        section_text = body[start:end].strip()
        sections.append((section_name, section_text))

    return sections


def split_long_text(text: str, max_chars: int = 700, overlap: int = 120) -> list[str]:
    if len(text) <= max_chars:
        return [text.strip()]

    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def load_incidents() -> list[dict[str, Any]]:
    incidents: list[dict[str, Any]] = []

    for path in sorted(SOURCE_INCIDENTS_DIR.glob("*.md")):
        if path.name in SKIP_FILES:
            continue

        text = path.read_text(encoding="utf-8")
        metadata, body = parse_frontmatter(text)

        if not metadata.get("incident_id") or not metadata.get("title"):
            continue

        incidents.append(
            {
                "doc_id": metadata["incident_id"],
                "source_file": path.name,
                "metadata": metadata,
                "body": body,
            }
        )

    return incidents


def chunk_text(incident: dict[str, Any]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    metadata = incident["metadata"]
    sections = split_markdown_sections(incident["body"])

    for section_name, section_text in sections:
        if not section_text:
            continue

        text_windows = split_long_text(section_text)

        for index, text_window in enumerate(text_windows, start=1):
            chunk_id = f"{incident['doc_id']}::{section_name}::{index}"

            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": text_window,
                    "metadata": {
                        "doc_id": incident["doc_id"],
                        "source_file": incident["source_file"],
                        "title": metadata.get("title"),
                        "services": metadata.get("services", []),
                        "severity": metadata.get("severity"),
                        "tags": metadata.get("tags", []),
                        "section": section_name,
                    },
                }
            )

    return chunks


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    incidents = load_incidents()
    all_chunks: list[dict[str, Any]] = []

    for incident in incidents:
        all_chunks.extend(chunk_text(incident))

    result = {
        "source_incident_count": len(incidents),
        "chunk_count": len(all_chunks),
        "chunks": all_chunks,
    }

    OUTPUT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "source_incident_count": len(incidents),
                "chunk_count": len(all_chunks),
                "output": str(OUTPUT_PATH),
                "sample_chunk": all_chunks[0] if all_chunks else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
