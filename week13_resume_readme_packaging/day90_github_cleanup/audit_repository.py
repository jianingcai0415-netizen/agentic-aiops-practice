"""Audit the real repository for GitHub submission risks."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.repository_audit import audit_repository


def main() -> None:
    parser = argparse.ArgumentParser(description="Find secrets, caches, forbidden files and empty READMEs.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("repository_audit_report.json"))
    args = parser.parse_args()

    report = audit_repository(args.repo_root)
    output = write_json(args.output, report)
    print(f"Repository audit: {report['status']}; blockers: {len(report['blockers'])}")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
