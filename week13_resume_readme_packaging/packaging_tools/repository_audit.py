from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .common import relative_path


SKIP_DIRECTORIES = {".git", ".venv", "node_modules"}
CACHE_DIRECTORIES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
FORBIDDEN_NAMES = {".DS_Store", "Thumbs.db"}
FORBIDDEN_SUFFIXES = {".pyc", ".pyo", ".log"}
SECRET_FILE_NAMES = {".env", "id_rsa", "credentials.json"}
SECRET_PATTERN = re.compile(r"(?:sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{8,}|AIza[A-Za-z0-9_-]{8,}|xox[baprs]-)")


def audit_repository(repo_root: Path, *, large_file_bytes: int = 10_000_000) -> dict[str, Any]:
    root = repo_root.resolve()
    secrets: list[str] = []
    caches: list[str] = []
    forbidden: list[str] = []
    empty_readmes: list[str] = []
    readme_count = 0
    large_files: list[dict[str, Any]] = []

    for directory, subdirs, filenames in __import__("os").walk(root):
        current = Path(directory)
        next_subdirs: list[str] = []
        for name in subdirs:
            candidate = current / name
            if name in CACHE_DIRECTORIES:
                caches.append(relative_path(candidate, root))
                continue
            if name in SKIP_DIRECTORIES:
                continue
            next_subdirs.append(name)
        subdirs[:] = next_subdirs

        for filename in filenames:
            path = current / filename
            rel = relative_path(path, root)
            lower_name = filename.lower()
            if path.stat().st_size > large_file_bytes:
                large_files.append({"path": rel, "size_bytes": path.stat().st_size})
            if filename in SECRET_FILE_NAMES or (filename.startswith(".env") and filename != ".env.example"):
                secrets.append(rel)
                continue
            is_sample_log = path.suffix.lower() == ".log" and filename.lower().startswith("sample")
            if filename in FORBIDDEN_NAMES or (path.suffix.lower() in FORBIDDEN_SUFFIXES and not is_sample_log):
                forbidden.append(rel)
            if lower_name == "readme.md":
                readme_count += 1
                if not path.read_text(encoding="utf-8", errors="ignore").strip():
                    empty_readmes.append(rel)
            if path.stat().st_size <= 1_000_000 and path.suffix.lower() in {".py", ".md", ".json", ".yml", ".yaml", ".txt", ".env"}:
                content = path.read_text(encoding="utf-8", errors="ignore")
                match = SECRET_PATTERN.search(content)
                if match and "example" not in match.group(0).lower() and rel not in secrets:
                    secrets.append(rel)

    dependency_files = {
        "requirements.txt": (root / "requirements.txt").is_file(),
        "pyproject.toml": (root / "pyproject.toml").is_file(),
        "package.json": (root / "package.json").is_file(),
        ".gitignore": (root / ".gitignore").is_file(),
    }
    missing_delivery_files: list[str] = []
    if not any((root / name).is_file() for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        missing_delivery_files.append("LICENSE")
    if not any((root / name).is_file() for name in ("requirements.txt", "pyproject.toml", "package.json")):
        missing_delivery_files.append("dependency_manifest")
    if not (root / "README.md").is_file():
        missing_delivery_files.append("README.md")
    blockers = [f"secret:{item}" for item in secrets] + [f"empty_readme:{item}" for item in empty_readmes] + [f"forbidden:{item}" for item in forbidden]
    return {
        "status": "pass" if not blockers else "fail",
        "blockers": blockers,
        "secrets": sorted(set(secrets)),
        "cache_directories": sorted(set(caches)),
        "forbidden_files": sorted(set(forbidden)),
        "empty_readmes": sorted(set(empty_readmes)),
        "readme_count": readme_count,
        "dependency_files": dependency_files,
        "large_files": sorted(large_files, key=lambda item: (-item["size_bytes"], item["path"])),
        "missing_delivery_files": missing_delivery_files,
        "notes": "扫描跳过 .venv、.git 和 node_modules；缓存目录作为清理提示，不等同于已提交风险。",
    }
