from pathlib import Path

from packaging_tools.inventory import build_highlights, build_inventory


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_inventory_collects_verifiable_week12_evidence() -> None:
    inventory = build_inventory(REPO_ROOT)

    assert inventory["project_root"] == str(REPO_ROOT)
    assert "week12_final_project" in inventory["weeks"]
    assert "week12_final_project/run_demo.py" in inventory["evidence_files"]
    assert "week12_final_project/aiops_rca/api/app.py" in inventory["evidence_files"]
    assert inventory["statistics"]["python_file_count"] > 50
    assert inventory["statistics"]["test_file_count"] >= 20
    api_entry = next(item for item in inventory["file_evidence"] if item["path"] == "week12_final_project/aiops_rca/api/app.py")
    assert len(api_entry["sha256"]) == 64
    assert api_entry["line_count"] > 20
    assert "create_app" in api_entry["functions"]


def test_highlights_reference_existing_evidence_files() -> None:
    highlights = build_highlights(build_inventory(REPO_ROOT), REPO_ROOT)

    assert len(highlights) == 3
    assert all(item["evidence"] for item in highlights)
    assert all((REPO_ROOT / evidence).exists() for item in highlights for evidence in item["evidence"])
