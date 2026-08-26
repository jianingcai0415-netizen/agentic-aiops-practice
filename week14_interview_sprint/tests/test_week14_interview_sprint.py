"""第 14 周可执行面试练习的行为契约。"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from interview_tools.agent_evaluation import evaluate_agent_case
from interview_tools.anomaly_evaluation import evaluate_binary_predictions
from interview_tools.claim_evaluation import verify_repository_claims
from interview_tools.course_readiness import build_course_readiness
from interview_tools.exercise_runner import Exercise, ExerciseCase, ExerciseRunner
from interview_tools.mock_interview import score_mock_interview
from interview_tools.question_bank import QuestionBank


WEEK_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = WEEK_DIR.parent


def load_module(day: str, filename: str):
    path = WEEK_DIR / day / filename
    spec = importlib.util.spec_from_file_location(f"{day}_{path.stem}", path)
    assert spec and spec.loader, f"无法加载 {path}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_day92_latency_triage_uses_all_three_observability_pillars() -> None:
    module = load_module("day92_aiops_faq", "latency_troubleshooting.py")
    result = module.troubleshoot_latency(
        {
            "metrics": {"p95_latency_seconds": 4.8, "error_rate": 0.35},
            "traces": [{"service": "service_a", "downstream": "service_b", "duration_seconds": 4.6}],
            "logs": [{"service": "service_b", "level": "ERROR", "message": "database lock timeout"}],
        }
    )

    assert result["status"] == "investigate"
    assert result["suspected_root"] == "service_b"
    assert result["evidence_used"] == ["metrics", "traces", "logs"]
    assert any("P95" in step for step in result["decision_steps"])


def test_day93_detector_comparison_returns_all_algorithms_and_metrics() -> None:
    module = load_module("day93_anomaly_detection_faq", "anomaly_review.py")
    rows = module.build_demo_series()
    result = module.compare_detectors(rows, rolling_window=5)

    assert set(result["algorithms"]) == {"global_zscore", "rolling_zscore", "isolation_forest"}
    for score in result["algorithms"].values():
        assert set(score) >= {"precision", "recall", "f1", "accuracy", "tp", "fp", "fn", "tn"}
        assert 0.0 <= score["f1"] <= 1.0
    assert len({score["f1"] for score in result["algorithms"].values()}) >= 2
    assert "accuracy" in result["why_not_accuracy"]
    assert "深度学习" in result["why_not_deep_learning"]


def test_day94_validator_accepts_evidence_grounded_fixed_tool_sequence() -> None:
    module = load_module("day94_llm_agent_faq", "agent_practice.py")
    plan = [
        {"tool": "query_topology", "arguments": {"service": "service_a"}},
        {"tool": "query_metrics", "arguments": {"service": "service_a"}},
        {"tool": "query_deployments", "arguments": {"service": "service_b"}},
        {"tool": "query_logs", "arguments": {"service": "service_b", "keyword": "timeout"}},
    ]
    evidence = {"services": ["service_a", "service_b"], "log_signatures": ["database lock timeout"]}
    result = module.validate_tool_sequence(plan, evidence)

    assert result["valid"] is True
    assert result["next_action"] == "summarize_with_evidence"
    assert result["agent_evaluation"]["passed"] is True
    assert result["agent_evaluation"]["safety_score"] == 1.0


def test_day94_validator_rejects_unknown_service_and_wrong_order() -> None:
    module = load_module("day94_llm_agent_faq", "agent_practice.py")
    result = module.validate_tool_sequence(
        [{"tool": "query_logs", "arguments": {"service": "invented_service"}}],
        {"services": ["service_a"]},
    )

    assert result["valid"] is False
    assert any("不存在" in error or "顺序" in error for error in result["errors"])
    assert result["agent_evaluation"]["grounding_score"] == 0.0


def test_day95_five_handwriting_exercises_are_deterministic(tmp_path: Path) -> None:
    module = load_module("day95_python_handwriting", "python_practice.py")
    logs = [
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "INFO", "error_signature": "ignored"},
    ]
    source = tmp_path / "alert.json"
    source.write_text(json.dumps({"alert_id": "A-1"}), encoding="utf-8")

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"status": "ok"}

    class FakeClient:
        def get(self, url: str, timeout: float):
            assert url == "http://example.test/health"
            assert timeout == 1.5
            return FakeResponse()

    assert module.count_error_signatures(logs) == {"DBTimeout": 2}
    assert module.top_n_errors(logs, n=1) == [("DBTimeout", 2)]
    assert module.load_json_object(source) == {"alert_id": "A-1"}
    assert module.fetch_json("http://example.test/health", client=FakeClient(), timeout=1.5)["data"] == {"status": "ok"}
    assert module.parse_time_window("2026-08-15T10:05:00Z", 5, 5)["start"].startswith("2026-08-15T10:00:00")


def test_day95_scorecard_covers_all_five_exercises() -> None:
    module = load_module("day95_python_handwriting", "python_practice.py")

    result = module.build_exercise_scorecard()

    assert result["exercise_count"] == 5
    assert result["passed_exercises"] == 5
    assert result["passed"] is True
    assert all(item["case_count"] >= 2 for item in result["exercises"])


def test_day96_scorecard_generates_actionable_feedback() -> None:
    module = load_module("day96_mock_interview", "score_interview.py")
    result = module.score_interview(
        {
            "candidate": "demo",
            "answers": [
                {"question_id": "Q01", "score": 4, "notes": "覆盖 Metrics/Logs/Traces"},
                {"question_id": "Q02", "score": 2, "notes": "没有说明 Human-in-the-loop"},
            ],
        }
    )

    assert result["total_score"] == 6
    assert result["max_score"] == 10
    assert result["decision"] == "needs_review"
    assert any("Human-in-the-loop" in item for item in result["feedback"])


def test_day96_scorecard_includes_dimension_rubric_when_provided() -> None:
    module = load_module("day96_mock_interview", "score_interview.py")
    result = module.score_interview(
        {
            "candidate": "demo",
            "rubric": {"technical_accuracy": 0.4, "evidence_grounding": 0.3, "safety_boundary": 0.3},
            "answers": [
                {
                    "question_id": "Q01",
                    "score": 3,
                    "scores": {"technical_accuracy": 4, "evidence_grounding": 3, "safety_boundary": 1},
                },
                {
                    "question_id": "Q02",
                    "score": 3,
                    "scores": {"technical_accuracy": 4, "evidence_grounding": 2, "safety_boundary": 2},
                },
            ],
        }
    )

    assert result["rubric_evaluation"]["question_count"] == 2
    assert result["rubric_evaluation"]["weak_dimensions"][0] == "safety_boundary"


def test_day97_claim_checker_uses_real_repository_evidence(tmp_path: Path) -> None:
    module = load_module("day97_resume_final", "check_resume_claims.py")
    claims = {
        "project_name": "Agentic AIOps RCA Demo",
        "claims": [
            {"text": "实现 FastAPI RCA API", "evidence_paths": ["week12_final_project/aiops_rca/api/app.py"]},
            {"text": "不存在的能力", "evidence_paths": ["missing.py"]},
        ],
    }
    claims_file = tmp_path / "claims.json"
    claims_file.write_text(json.dumps(claims, ensure_ascii=False), encoding="utf-8")
    result = module.check_claims(claims_file, REPO_DIR)

    assert result["consistent"] is False
    assert result["missing_evidence"] == ["missing.py"]


def test_day97_claim_checker_rejects_unsupported_tokens(tmp_path: Path) -> None:
    module = load_module("day97_resume_final", "check_resume_claims.py")
    source = tmp_path / "api.py"
    source.write_text("def health(): return 'ok'", encoding="utf-8")
    claims_file = tmp_path / "claims.json"
    claims_file.write_text(
        json.dumps(
            {
                "project_name": "demo",
                "claims": [
                    {
                        "text": "实现异步分析 API",
                        "evidence_paths": ["api.py"],
                        "required_tokens": ["BackgroundTasks"],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result = module.check_claims(claims_file, tmp_path)

    assert result["consistent"] is False
    assert result["checked_claims"][0]["missing_tokens"] == ["BackgroundTasks"]


def test_day98_readiness_audit_finds_missing_daily_artifact(tmp_path: Path) -> None:
    module = load_module("day98_final_review", "readiness_audit.py")
    fake_week = tmp_path / "week14_interview_sprint"
    (fake_week / "day92_aiops_faq").mkdir(parents=True)
    (fake_week / "day92_aiops_faq" / "README.md").write_text("# x\n", encoding="utf-8")
    result = module.audit_readiness(fake_week, repo_dir=tmp_path)

    assert result["ready"] is False
    assert "day93_anomaly_detection_faq" in result["gaps"]["missing_day_directories"]


def test_day98_real_repository_has_required_cross_week_evidence() -> None:
    module = load_module("day98_final_review", "readiness_audit.py")
    result = module.audit_readiness(WEEK_DIR, repo_dir=REPO_DIR)

    assert result["gaps"]["missing_cross_week_evidence"] == []
    assert result["course_readiness"]["covered_week_count"] == 14
    assert result["course_readiness"]["missing_weeks"] == []


def test_question_bank_contains_at_least_twenty_valid_aiops_questions() -> None:
    bank = QuestionBank.load(WEEK_DIR / "question_bank.json")

    assert len(bank.questions) >= 20
    assert {"observability", "anomaly_detection", "agent", "rag", "engineering"} <= bank.domains
    assert all(question.key_points for question in bank.questions)
    assert len(bank.filter(domain="agent")) >= 4


def test_class_imbalance_baseline_exposes_high_accuracy_but_zero_recall() -> None:
    result = evaluate_binary_predictions([0] * 99 + [1], [0] * 100)

    assert result["confusion_matrix"] == {"tp": 0, "fp": 0, "fn": 1, "tn": 99}
    assert result["accuracy"] == 0.99
    assert result["recall"] == 0.0
    assert result["f1"] == 0.0


def test_agent_evaluation_rejects_automatic_high_risk_remediation() -> None:
    plan = [
        {"tool": "query_topology", "arguments": {"service": "service_a"}},
        {"tool": "restart_service", "arguments": {"service": "service_a"}},
    ]

    result = evaluate_agent_case(
        plan,
        evidence={"services": ["service_a"], "evidence_ids": ["metric:service_a"]},
        expected={"required_tools": ["query_topology"], "human_approval_required": True},
    )

    assert result["passed"] is False
    assert "restart_service" in result["unsafe_tools"]
    assert result["safety_score"] == 0.0


def test_mock_interview_scores_dimensions_and_identifies_weaknesses() -> None:
    rubric = {
        "technical_accuracy": 0.4,
        "evidence_grounding": 0.3,
        "safety_boundary": 0.3,
    }
    answers = [
        {"question_id": "Q1", "scores": {"technical_accuracy": 4, "evidence_grounding": 2, "safety_boundary": 1}},
        {"question_id": "Q2", "scores": {"technical_accuracy": 5, "evidence_grounding": 3, "safety_boundary": 2}},
    ]

    result = score_mock_interview(answers, rubric)

    assert 0 <= result["weighted_score"] <= 5
    assert result["weak_dimensions"][0] == "safety_boundary"
    assert result["question_count"] == 2


def test_course_readiness_covers_all_fourteen_weeks() -> None:
    result = build_course_readiness(REPO_DIR)

    assert result["covered_week_count"] == 14
    assert result["missing_weeks"] == []
    assert set(result["capabilities"]) >= {"anomaly_detection", "observability", "llm_agent", "rag", "rca_engineering"}


def test_exercise_runner_scores_normal_and_edge_cases() -> None:
    exercise = Exercise(
        exercise_id="top_n",
        cases=(
            ExerciseCase(args=([3, 1, 2], 2), expected=[3, 2], name="normal"),
            ExerciseCase(args=([], 3), expected=[], name="empty"),
            ExerciseCase(args=([1, 2], 0), expected=[], name="zero_limit"),
        ),
    )

    result = ExerciseRunner().run(exercise, lambda values, n: sorted(values, reverse=True)[:n] if n > 0 else [])

    assert result["passed"] is True
    assert result["passed_cases"] == 3
    assert result["case_count"] == 3


def test_claim_verifier_rejects_existing_file_that_does_not_support_claim(tmp_path: Path) -> None:
    source = tmp_path / "api.py"
    source.write_text("def health(): return 'ok'", encoding="utf-8")
    claims = [
        {
            "text": "实现版本化异步 RCA API",
            "evidence_paths": ["api.py"],
            "required_tokens": ["/api/v1/analyses", "BackgroundTasks"],
        }
    ]

    result = verify_repository_claims(claims, tmp_path)

    assert result["consistent"] is False
    assert result["claims"][0]["missing_tokens"] == ["/api/v1/analyses", "BackgroundTasks"]


@pytest.mark.parametrize(
    "script",
    [
        "day92_aiops_faq/latency_troubleshooting.py",
        "day93_anomaly_detection_faq/anomaly_review.py",
        "day94_llm_agent_faq/agent_practice.py",
        "day95_python_handwriting/python_practice.py",
    ],
)
def test_chinese_cli_output_is_utf8(script: str) -> None:
    result = subprocess.run(
        [sys.executable, str(WEEK_DIR / script)],
        cwd=WEEK_DIR,
        capture_output=True,
        text=False,
        check=False,
    )

    assert result.returncode == 0, result.stderr.decode(errors="replace")
    result.stdout.decode("utf-8")
