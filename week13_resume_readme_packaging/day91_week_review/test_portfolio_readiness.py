from packaging_tools.readiness import build_portfolio_readiness
from packaging_tools.readiness import build_portfolio_manifest


def test_readiness_is_blocked_when_a_required_audit_fails() -> None:
    report = build_portfolio_readiness(
        {
            "inventory": {"status": "pass"},
            "readme": {"status": "pass"},
            "resume": {"status": "pass"},
            "demo": {"status": "pass"},
            "repository": {"status": "fail", "blockers": ["secret"]},
        }
    )

    assert report["ready_for_github"] is False
    assert report["blockers"] == ["secret"]


def test_readiness_is_ready_when_all_required_audits_pass() -> None:
    report = build_portfolio_readiness({name: {"status": "pass"} for name in ("inventory", "readme", "resume", "demo", "repository")})

    assert report["ready_for_github"] is True


def test_portfolio_manifest_keeps_artifact_hash_and_source_traceability(tmp_path) -> None:
    artifact = tmp_path / "report.json"
    artifact.write_text('{"status":"pass"}', encoding="utf-8")

    manifest = build_portfolio_manifest(
        {"week12_test_report": artifact},
        source_paths={"week12_test_report": ["week12_final_project/tests/test_api.py"]},
    )

    item = manifest["artifacts"][0]
    assert item["name"] == "week12_test_report"
    assert len(item["sha256"]) == 64
    assert item["sources"] == ["week12_final_project/tests/test_api.py"]
