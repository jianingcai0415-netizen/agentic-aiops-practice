from pathlib import Path

from packaging_tools.readme_quality import REQUIRED_SECTIONS, audit_readme_file, audit_readme_text, check_documented_commands


def test_readme_audit_reports_missing_required_sections() -> None:
    result = audit_readme_text("# Demo\n\n只有项目说明。")

    assert "快速开始" in result["missing_sections"]
    assert result["passed"] is False


def test_readme_audit_accepts_complete_structure_and_known_commands(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "run_demo.py").write_text("print('ok')", encoding="utf-8")
    text = "\n".join(f"## {section}\n内容" for section in REQUIRED_SECTIONS)
    text += "\n```powershell\npython .\\run_demo.py\n```"

    result = audit_readme_text(text)
    commands = check_documented_commands(text, project)

    assert result["passed"] is True
    assert commands["invalid_commands"] == []


def test_readme_file_audit_rejects_stale_local_link(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    text = "\n".join(f"## {section}\n内容" for section in REQUIRED_SECTIONS)
    text += "\n[missing architecture](docs/architecture.md)"
    readme.write_text(text, encoding="utf-8")

    result = audit_readme_file(readme, tmp_path)

    assert result["passed"] is False
    assert result["link_check"]["missing_links"] == ["docs/architecture.md"]
