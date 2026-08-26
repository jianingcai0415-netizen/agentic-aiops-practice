"""Audit the Week12 README structure and local command targets."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.readme_quality import audit_readme_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the main RCA project README before GitHub submission.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("readme_quality_report.json"))
    args = parser.parse_args()

    project_dir = args.repo_root / "week12_final_project"
    report = audit_readme_file(project_dir / "README.md", project_dir)
    output = write_json(args.output, report)
    print(f"README passed: {report['passed']}; missing sections: {report['missing_sections']}")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
