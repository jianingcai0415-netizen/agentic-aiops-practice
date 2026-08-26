from __future__ import annotations

import re
from pathlib import Path
from typing import Any


REQUIRED_SECTIONS = ["项目定位", "快速开始", "架构与数据流", "接口与样例", "验证与验收", "当前限制"]

SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "项目定位": ("项目定位", "项目定位与边界", "本周定位"),
    "快速开始": ("快速开始",),
    "架构与数据流": ("架构", "目录与职责", "数据流"),
    "接口与样例": ("接口", "API", "请求体", "报告样例"),
    "验证与验收": ("一键验证", "验证", "验收"),
    "当前限制": ("当前限制", "限制与生产升级", "项目边界"),
}


def audit_readme_text(text: str) -> dict[str, Any]:
    headings = re.findall(r"^#{1,6}\s+(.+?)\s*$", text, flags=re.MULTILINE)
    searchable = text
    missing = [
        section
        for section in REQUIRED_SECTIONS
        if not any(alias in searchable for alias in SECTION_ALIASES[section])
    ]
    return {
        "passed": not missing,
        "headings": headings,
        "missing_sections": missing,
        "word_count": len(re.findall(r"\S+", text)),
    }


def _command_targets(text: str) -> list[str]:
    targets: list[str] = []
    for line in text.splitlines():
        match = re.search(r"(?:python(?:\.exe)?|Scripts\\python\.exe)\s+(?:-B\s+)?(?:\.\\)?([^\s]+\.py)", line)
        if match:
            targets.append(match.group(1).replace("/", "\\"))
        script_match = re.search(r"(?:^|\s)(\.\\[^\s]+\.ps1)(?:\s|$)", line)
        if script_match:
            targets.append(script_match.group(1)[2:])
    return targets


def check_documented_commands(text: str, project_dir: Path) -> dict[str, Any]:
    targets = _command_targets(text)
    invalid = [target for target in targets if not (project_dir / target).is_file()]
    return {"commands_checked": targets, "invalid_commands": invalid, "passed": not invalid}


def audit_readme_file(readme_path: Path, command_root: Path) -> dict[str, Any]:
    text = readme_path.read_text(encoding="utf-8")
    result = audit_readme_text(text)
    result["command_check"] = check_documented_commands(text, command_root)
    links = re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text)
    local_links = [link.split("#", 1)[0] for link in links if link and not link.startswith(("http://", "https://", "mailto:", "#"))]
    missing_links = [link for link in local_links if not (readme_path.parent / link).resolve().exists()]
    result["link_check"] = {
        "local_links": local_links,
        "missing_links": missing_links,
        "passed": not missing_links,
    }
    result["passed"] = result["passed"] and result["command_check"]["passed"] and not missing_links
    return result
