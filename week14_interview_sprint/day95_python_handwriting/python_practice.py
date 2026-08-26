"""Day95：五道无需网络即可测试的 Python 手写题参考实现。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

WEEK_DIR = Path(__file__).resolve().parents[1]
if str(WEEK_DIR) not in sys.path:
    sys.path.insert(0, str(WEEK_DIR))

from interview_tools.exercise_runner import Exercise, ExerciseCase, ExerciseRunner


DAY_DIR = Path(__file__).resolve().parent


class HttpClient(Protocol):
    def get(self, url: str, timeout: float) -> Any: ...


def count_error_signatures(logs: list[dict[str, Any]]) -> dict[str, int]:
    """题 1：只统计 ERROR/CRITICAL 日志的错误签名。"""
    counts = Counter(
        str(row.get("error_signature", "unknown"))
        for row in logs
        if row.get("level") in {"ERROR", "CRITICAL"}
    )
    return dict(counts)


def top_n_errors(logs: list[dict[str, Any]], n: int = 3) -> list[tuple[str, int]]:
    """题 2：按出现次数返回 Top N，次数相同按签名排序以保证确定性。"""
    if n <= 0:
        return []
    return sorted(count_error_signatures(logs).items(), key=lambda item: (-item[1], item[0]))[:n]


def load_json_object(path: str | Path) -> dict[str, Any]:
    """题 3：读取 JSON 对象；数组或其他类型明确报错。"""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("JSON 根节点必须是对象。")
    return payload


def fetch_json(url: str, client: HttpClient, timeout: float = 3.0) -> dict[str, Any]:
    """题 4：请求 URL，依赖注入 client 以便离线测试。"""
    try:
        response = client.get(url, timeout=timeout)
        status_code = int(getattr(response, "status_code", 200))
        if status_code >= 400:
            return {"status": "error", "error_type": "HttpStatusError", "message": f"HTTP {status_code}"}
        return {"status": "ok", "data": response.json()}
    except Exception as exc:
        return {"status": "error", "error_type": type(exc).__name__, "message": str(exc)}


def parse_time_window(starts_at: str, before_minutes: int = 5, after_minutes: int = 5) -> dict[str, str]:
    """题 5：从告警中心时间解析前后窗口，统一输出 ISO 8601。"""
    if before_minutes < 0 or after_minutes < 0:
        raise ValueError("窗口分钟数不能为负数。")
    center = datetime.fromisoformat(starts_at.replace("Z", "+00:00"))
    return {
        "start": (center - timedelta(minutes=before_minutes)).isoformat(),
        "end": (center + timedelta(minutes=after_minutes)).isoformat(),
    }


class DemoClient:
    def get(self, url: str, timeout: float) -> Any:
        class Response:
            status_code = 200

            @staticmethod
            def json() -> dict[str, str]:
                return {"endpoint": url, "status": "healthy"}

        return Response()


class FailingDemoClient:
    def get(self, url: str, timeout: float) -> Any:
        raise TimeoutError(f"request timed out after {timeout}s")


def build_exercise_scorecard() -> dict[str, Any]:
    """Run deterministic normal and edge cases for all five exercises."""

    logs = [
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "INFO", "error_signature": "ignored"},
    ]
    exercises = (
        (Exercise("count_error_signatures", (
            ExerciseCase(args=(logs,), expected={"DBTimeout": 2}, name="normal"),
            ExerciseCase(args=([],), expected={}, name="empty"),
        )), count_error_signatures),
        (Exercise("top_n_errors", (
            ExerciseCase(args=(logs, 1), expected=[("DBTimeout", 2)], name="normal"),
            ExerciseCase(args=(logs, 0), expected=[], name="zero_limit"),
        )), top_n_errors),
        (Exercise("load_json_object", (
            ExerciseCase(
                args=(DAY_DIR / "practice_alert.json",),
                expected={"alert_id": "A-95", "service": "service_a", "severity": "warning"},
                name="valid_object",
            ),
            ExerciseCase(
                args=(DAY_DIR / "missing.json",),
                expected_exception=FileNotFoundError,
                name="missing_file",
            ),
        )), load_json_object),
        (Exercise("fetch_json", (
            ExerciseCase(
                args=("http://demo.local/health", DemoClient(), 1.0),
                expected={"status": "ok", "data": {"endpoint": "http://demo.local/health", "status": "healthy"}},
                name="http_200",
            ),
            ExerciseCase(
                args=("http://demo.local/health", FailingDemoClient(), 1.0),
                expected={"status": "error", "error_type": "TimeoutError", "message": "request timed out after 1.0s"},
                name="timeout",
            ),
        )), fetch_json),
        (Exercise("parse_time_window", (
            ExerciseCase(
                args=("2026-08-15T10:05:00Z", 5, 5),
                expected={"start": "2026-08-15T10:00:00+00:00", "end": "2026-08-15T10:10:00+00:00"},
                name="utc_window",
            ),
            ExerciseCase(
                args=("2026-08-15T10:05:00Z", -1, 5),
                expected_exception=ValueError,
                name="negative_window",
            ),
        )), parse_time_window),
    )
    runner = ExerciseRunner()
    results = [runner.run(exercise, submission) for exercise, submission in exercises]
    passed_exercises = sum(result["passed"] for result in results)
    return {
        "passed": passed_exercises == len(results),
        "passed_exercises": passed_exercises,
        "exercise_count": len(results),
        "exercises": results,
        "security_boundary": "只运行已导入的可信 callable；任意候选源码必须放进受限子进程或容器。",
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Day95 Python handwriting demo")
    parser.add_argument("--json", type=Path, help="可选：读取一个 JSON 对象")
    args = parser.parse_args()
    logs = [
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "ERROR", "error_signature": "DBTimeout"},
        {"level": "CRITICAL", "error_signature": "SSLError"},
        {"level": "INFO", "error_signature": "ignored"},
    ]
    result: dict[str, Any] = {
        "counts": count_error_signatures(logs),
        "top_n": top_n_errors(logs, 2),
        "request": fetch_json("http://demo.local/health", DemoClient()),
        "window": parse_time_window("2026-08-15T10:05:00Z"),
        "scorecard": build_exercise_scorecard(),
    }
    if args.json:
        result["loaded_json"] = load_json_object(args.json)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
