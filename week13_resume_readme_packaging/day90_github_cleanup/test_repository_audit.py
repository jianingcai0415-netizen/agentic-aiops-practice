from pathlib import Path

from packaging_tools.repository_audit import audit_repository


def test_repository_audit_finds_secret_cache_forbidden_file_and_empty_readme(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("", encoding="utf-8")
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-example-secret", encoding="utf-8")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "debug.log").write_text("debug", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")

    report = audit_repository(tmp_path)

    assert ".env" in report["secrets"]
    assert "__pycache__" in report["cache_directories"]
    assert "debug.log" in report["forbidden_files"]
    assert "README.md" in report["empty_readmes"]
    assert report["dependency_files"]["requirements.txt"] is True


def test_repository_audit_keeps_explicit_sample_log_as_reproducible_input(tmp_path: Path) -> None:
    (tmp_path / "sample.log").write_text("INFO example log", encoding="utf-8")

    report = audit_repository(tmp_path)

    assert "sample.log" not in report["forbidden_files"]


def test_repository_audit_reports_large_files_and_missing_delivery_contract(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("# project", encoding="utf-8")
    (tmp_path / "model.bin").write_bytes(b"0" * 1025)

    report = audit_repository(tmp_path, large_file_bytes=1024)

    assert report["large_files"][0]["path"] == "model.bin"
    assert "LICENSE" in report["missing_delivery_files"]
    assert "dependency_manifest" in report["missing_delivery_files"]
