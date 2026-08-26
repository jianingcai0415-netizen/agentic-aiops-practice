from pathlib import Path

from packaging_tools.inventory import build_inventory
from packaging_tools.resume_checks import REQUIRED_KEYWORDS, audit_resume_claims, build_resume_descriptions, verify_claim_records


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_resume_descriptions_cover_required_aiops_keywords() -> None:
    descriptions = build_resume_descriptions(build_inventory(REPO_ROOT))

    assert all(keyword in descriptions["detailed"] for keyword in REQUIRED_KEYWORDS)


def test_claim_audit_rejects_unverifiable_performance_number() -> None:
    audit = audit_resume_claims("实现 99.99% 可用性 RCA 平台", {"FastAPI": ["week12_final_project/aiops_rca/api/app.py"]})

    assert audit["passed"] is False
    assert "99.99%" in audit["unsupported_claims"]


def test_structured_claim_accepts_numeric_value_only_with_machine_evidence(tmp_path: Path) -> None:
    evidence = tmp_path / "test_summary.json"
    evidence.write_text('{"passed": 35, "failed": 0}', encoding="utf-8")
    claims = [
        {
            "claim": "Week12 自动化测试 35 项全部通过",
            "evidence_path": str(evidence),
            "json_path": "passed",
            "expected_value": 35,
        }
    ]

    result = verify_claim_records(claims)

    assert result["passed"] is True
    assert result["claims"][0]["verified_value"] == 35
