"""Day97：检查简历表述是否存在真实仓库证据。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DAY_DIR = Path(__file__).resolve().parent
REPO_DIR = DAY_DIR.parents[1]
WEEK_DIR = DAY_DIR.parent
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from interview_tools.claim_evaluation import verify_repository_claims


def check_claims(claims_file: str | Path, repo_dir: str | Path = REPO_DIR) -> dict[str, Any]:
    claims = json.loads(Path(claims_file).read_text(encoding="utf-8"))
    root = Path(repo_dir)
    unsupported: list[str] = []
    for claim in claims.get("claims", []):
        text = str(claim.get("text", ""))
        if any(token in text.lower() for token in ("99.9%", "100%", "零误报", "生产级")):
            unsupported.append(text)
    verification = verify_repository_claims(claims.get("claims", []), root)
    missing = sorted(
        {path for row in verification["claims"] for path in row["missing_paths"]}
    )
    return {
        "project_name": claims.get("project_name", ""),
        "consistent": verification["consistent"] and not unsupported,
        "checked_claims": verification["claims"],
        "missing_evidence": missing,
        "unsupported_claims": unsupported,
        "verification_summary": {
            "claim_count": verification["claim_count"],
            "valid_claim_count": verification["valid_claim_count"],
        },
        "rule": "只保留能在仓库中找到代码、测试或文档证据的表述；不虚构线上性能数字。",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Day97 resume claim consistency checker")
    parser.add_argument("--claims", type=Path, default=DAY_DIR / "resume_claims.json")
    parser.add_argument("--output", type=Path, default=DAY_DIR / "resume_consistency_result.json")
    args = parser.parse_args()
    result = check_claims(args.claims)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"consistent={result['consistent']} checked={len(result['checked_claims'])} output={args.output}")


if __name__ == "__main__":
    main()
