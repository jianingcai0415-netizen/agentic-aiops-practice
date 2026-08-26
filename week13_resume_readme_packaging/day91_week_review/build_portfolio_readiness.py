"""Aggregate Week13 evidence into a GitHub and interview readiness report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.demo import verify_demo_report
from packaging_tools.inventory import build_highlights, build_inventory
from packaging_tools.readiness import build_portfolio_readiness
from packaging_tools.readme_quality import audit_readme_file
from packaging_tools.repository_audit import audit_repository
from packaging_tools.resume_checks import REQUIRED_KEYWORDS, audit_resume_claims


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Week13 portfolio readiness report.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("portfolio_readiness_report.json"))
    args = parser.parse_args()

    inventory = build_inventory(args.repo_root)
    highlights = build_highlights(inventory, args.repo_root)
    readme = audit_readme_file(args.repo_root / "week12_final_project" / "README.md", args.repo_root / "week12_final_project")
    resume_path = WEEK_DIR / "day88_resume_descriptions" / "resume_descriptions.md"
    resume_text = resume_path.read_text(encoding="utf-8") if resume_path.is_file() else ""
    resume_check = audit_resume_claims(resume_text, {keyword: ["verified by Day88 audit"] for keyword in REQUIRED_KEYWORDS})
    resume_check["missing_required_keywords"] = [keyword for keyword in REQUIRED_KEYWORDS if keyword not in resume_text]
    resume_check["passed"] = resume_check["passed"] and not resume_check["missing_required_keywords"]
    demo_path = WEEK_DIR / "day89_demo_materials" / "demo_output_report.json"
    demo = verify_demo_report(demo_path) if demo_path.is_file() else {"passed": False, "missing_fields": ["run Day89 demo first"]}
    repository = audit_repository(args.repo_root)
    audits = {
        "inventory": {"status": "pass" if len(highlights) == 3 else "fail", "blockers": ["expected three evidence-backed highlights"]},
        "readme": {"status": "pass" if readme["passed"] else "fail", "blockers": ["Week12 README audit failed"]},
        "resume": {"status": "pass" if resume_check["passed"] else "fail", "blockers": ["Resume claim audit failed"]},
        "demo": {"status": "pass" if demo["passed"] else "fail", "blockers": demo.get("missing_fields", ["Demo report unavailable"])},
        "repository": repository,
    }
    report = build_portfolio_readiness(audits)
    report["evidence_summary"] = {"highlight_count": len(highlights), "week12_readme": readme, "demo": demo}
    output = write_json(args.output, report)
    print(f"Ready for GitHub: {report['ready_for_github']}")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
