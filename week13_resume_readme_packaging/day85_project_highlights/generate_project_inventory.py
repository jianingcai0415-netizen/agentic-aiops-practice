"""Generate evidence-backed inventory and project highlights for Day 85."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WEEK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEEK_DIR))

from packaging_tools.common import repository_root, write_json
from packaging_tools.inventory import build_highlights, build_inventory


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Week13 project inventory from real repository files.")
    parser.add_argument("--repo-root", type=Path, default=repository_root())
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("project_inventory.json"))
    args = parser.parse_args()

    inventory = build_inventory(args.repo_root)
    inventory["highlights"] = build_highlights(inventory, args.repo_root)
    output = write_json(args.output, inventory)
    print(f"Inventory: {len(inventory['evidence_files'])} evidence files, {len(inventory['highlights'])} highlights")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()
