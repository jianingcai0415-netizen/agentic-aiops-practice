"""Repository-backed validation for resume and project claims."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Iterable


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_repository_claims(claims: Iterable[dict[str, Any]], repo_root: str | Path) -> dict[str, Any]:
    """Verify evidence paths and claim-specific tokens against repository files."""

    root = Path(repo_root).resolve()
    rows: list[dict[str, Any]] = []
    for claim in claims:
        relative_paths = [str(value) for value in claim.get("evidence_paths", [])]
        required_tokens = [str(value) for value in claim.get("required_tokens", [])]
        existing_paths: list[Path] = []
        missing_paths: list[str] = []
        for relative_path in relative_paths:
            candidate = (root / relative_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                missing_paths.append(relative_path)
                continue
            if candidate.is_file():
                existing_paths.append(candidate)
            else:
                missing_paths.append(relative_path)

        evidence_text = "\n".join(
            path.read_text(encoding="utf-8", errors="replace") for path in existing_paths
        )
        missing_tokens = [token for token in required_tokens if token not in evidence_text]
        row_valid = bool(relative_paths) and not missing_paths and not missing_tokens
        rows.append(
            {
                "text": str(claim.get("text", "")),
                "valid": row_valid,
                "evidence_paths": relative_paths,
                "missing_paths": missing_paths,
                "required_tokens": required_tokens,
                "missing_tokens": missing_tokens,
                "evidence_sha256": {
                    str(path.relative_to(root)): _sha256(path) for path in existing_paths
                },
            }
        )

    return {
        "consistent": bool(rows) and all(row["valid"] for row in rows),
        "claim_count": len(rows),
        "valid_claim_count": sum(row["valid"] for row in rows),
        "claims": rows,
    }
