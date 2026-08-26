import json
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
INCIDENTS_DIR = BASE_DIR / "incidents"

REQUIRED_META = ["incident_id", "title", "services", "severity", "tags"]
REQUIRED_SECTIONS = [
    "## Symptoms",
    "## Metrics",
    "## Logs",
    "## Root Cause",
    "## Mitigation",
]


def parse_value(value: str) -> Any:
    value = value.strip()

    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [item.strip() for item in inner.split(",")]

    return value


def parse_frontmatter(text: str) -> dict[str, Any]:
    lines = text.splitlines()

    if not lines or lines[0].strip() != "---":
        return {}

    metadata: dict[str, Any] = {}

    for line in lines[1:]:
        if line.strip() == "---":
            break

        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        metadata[key.strip()] = parse_value(value)

    return metadata


def validate_case(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    metadata = parse_frontmatter(text)

    missing_meta = [key for key in REQUIRED_META if not metadata.get(key)]
    missing_sections = [section for section in REQUIRED_SECTIONS if section not in text]

    return {
        "file": path.name,
        "incident_id": metadata.get("incident_id"),
        "title": metadata.get("title"),
        "valid": not missing_meta and not missing_sections,
        "missing_meta": missing_meta,
        "missing_sections": missing_sections,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    paths = [
        path
        for path in sorted(INCIDENTS_DIR.glob("*.md"))
        if path.name != "incident_template.md"
    ]
    results = [validate_case(path) for path in paths]

    output = {
        "case_count": len(results),
        "valid_count": sum(item["valid"] for item in results),
        "invalid_cases": [item for item in results if not item["valid"]],
        "cases": results,
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
