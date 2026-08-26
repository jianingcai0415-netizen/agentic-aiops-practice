import json
from json import JSONDecodeError
from typing import Any

REQUIRED_FIELDS = [
    "summary",
    "severity",
    "suspected_service",
    "root_cause_hypothesis",
    "evidence",
    "next_steps",
    "confidence",
    "need_more_info",
    "safe_to_auto_recover",
]

VALID_SEVERITIES = {"critical", "warning", "info"}
VALID_CONFIDENCE = {"low", "medium", "high"}


def extract_json_object(text: str) -> str:
    """
    Extract the first complete JSON object from an LLM response.

    This function handles common LLM output drift:
    1. Markdown code fences.
    2. Extra chatter before or after the JSON object.
    3. Nested objects and arrays inside JSON.
    """
    text = text.strip()

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    start = text.find("{")
    if start == -1:  # 代表没找到
        raise ValueError("No JSON object start '{' found in LLM output.")

    brace_count = 0
    in_string = False
    escape_next = False

    for index in range(start, len(text)):
        char = text[index]

        if escape_next:
            escape_next = False
            continue

        if char == "\\":
            escape_next = True
            continue

        if char == '"':
            in_string = not in_string
            continue

        if in_string:
            continue

        if char == "{":
            brace_count += 1
        elif char == "}":
            brace_count -= 1
            if brace_count == 0:
                return text[start : index + 1]

    raise ValueError("JSON object is incomplete. Missing closing '}'.")


def validate_llm_result(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"missing required field: {field}")

    if "severity" in data and data["severity"] not in VALID_SEVERITIES:
        errors.append(f"severity must be one of {sorted(VALID_SEVERITIES)}")

    if "confidence" in data and data["confidence"] not in VALID_CONFIDENCE:
        errors.append(f"confidence must be one of {sorted(VALID_CONFIDENCE)}")

    if "evidence" in data and not isinstance(data["evidence"], list):
        errors.append("evidence must be a list")

    if "next_steps" in data and not isinstance(data["next_steps"], list):
        errors.append("next_steps must be a list")

    if "need_more_info" in data and not isinstance(data["need_more_info"], bool):
        errors.append("need_more_info must be a boolean")

    if "safe_to_auto_recover" in data and not isinstance(
        data["safe_to_auto_recover"], bool
    ):
        errors.append("safe_to_auto_recover must be a boolean")

    return errors


def build_retry_instruction(raw_output: str, error_message: str) -> str:
    # 让AI改正自己的 JSON 输出格式错误,同时把它自己的输出原封不动还给它
    return (
        "Your previous output could not be parsed as valid JSON.\n\n"
        f"Parser error:\n{error_message}\n\n"
        f"Previous output:\n{raw_output}\n\n"
        "Please retry and follow these rules strictly:\n"
        "1. Output exactly one JSON object.\n"
        "2. Do not wrap the JSON in Markdown code fences.\n"
        "3. Do not add any explanation before or after the JSON.\n"
        "4. Include all required fields: "
        "summary, severity, suspected_service, root_cause_hypothesis, "
        "evidence, next_steps, confidence, need_more_info, safe_to_auto_recover."
    )


def parse_llm_json(raw_output: str) -> dict[str, Any]:
    try:
        json_text = extract_json_object(raw_output)
        data = json.loads(json_text)
    except (ValueError, JSONDecodeError) as error:
        return {
            "status": "error",
            "stage": "parse",
            "message": str(error),
            "retry_instruction": build_retry_instruction(raw_output, str(error)),
        }

    if not isinstance(data, dict):
        message = "LLM output must be a JSON object."
        return {
            "status": "error",
            "stage": "schema",
            "message": message,
            "retry_instruction": build_retry_instruction(raw_output, message),
        }

    schema_errors = validate_llm_result(data)
    if schema_errors:
        message = "; ".join(schema_errors)
        return {
            "status": "error",
            "stage": "schema",
            "message": message,
            "retry_instruction": build_retry_instruction(raw_output, message),
        }

    return {
        "status": "ok",
        "data": data,
    }


def build_valid_json_text(
    summary: str = "Service A latency and error rate increased.",
    severity: str = "critical",
    suspected_service: str = "service_b",
    confidence: str = "high",
    need_more_info: bool = False,
) -> str:
    data = {
        "summary": summary,
        "severity": severity,
        "suspected_service": suspected_service,
        "root_cause_hypothesis": "Service B inventory database timeout affected Service A.",
        "evidence": [
            {
                "type": "metric",
                "detail": "p95_latency_seconds=2.31 exceeded threshold=1.0",
            },
            {
                "type": "log",
                "detail": "service_b inventory_db_lookup_failed",
            },
        ],
        "next_steps": [
            "Query logs by trace_id.",
            "Check Service B inventory database status.",
        ],
        "confidence": confidence,
        "need_more_info": need_more_info,
        "safe_to_auto_recover": False,
    }
    return json.dumps(data, ensure_ascii=True, indent=2)


def demo() -> None:
    good_output = build_valid_json_text()

    markdown_polluted_output = (
        "```json\n"
        + build_valid_json_text(
            summary="Service A returned 502.",
            confidence="medium",
            need_more_info=True,
        )
        + "\n```"
    )

    chatter_output = (
        "Here is my analysis:\n"
        + build_valid_json_text(
            summary="Service A latency increased.",
            severity="warning",
            confidence="medium",
            need_more_info=True,
        )
        + "\nHope this helps."
    )

    broken_output = """
{
  "summary": "Service A latency increased.",
  "severity": "critical",
  "suspected_service": "service_b"
"""

    missing_field_output = """
{
  "summary": "Service A latency increased.",
  "severity": "critical",
  "suspected_service": "service_b",
  "root_cause_hypothesis": "Service B slow call.",
  "evidence": [],
  "next_steps": [],
  "confidence": "high"
}
"""

    cases = {
        "good_output": (good_output, "ok", None),
        "markdown_polluted_output": (markdown_polluted_output, "ok", None),
        "chatter_output": (chatter_output, "ok", None),
        "broken_output": (broken_output, "error", "parse"),  # 内科（语法格式病）
        "missing_field_output": (
            missing_field_output,
            "error",
            "schema",
        ),  # 外科（器官缺失病）
    }

    failed = 0

    for name, (raw_output, expected_status, expected_stage) in cases.items():
        result = parse_llm_json(raw_output)
        actual_status = result.get("status")
        actual_stage = result.get("stage")

        passed = actual_status == expected_status
        if expected_stage is not None:
            passed = passed and actual_stage == expected_stage

        if not passed:
            failed += 1

        print("=" * 80)
        print(f"case: {name}")
        print(f"expected: status={expected_status}, stage={expected_stage}")
        print(f"actual:   status={actual_status}, stage={actual_stage}")
        print(f"result:   {'PASS' if passed else 'FAIL'}")

        if actual_status == "error":
            print(f"message:  {result.get('message')}")
        else:
            data = result["data"]
            print(f"summary:  {data['summary']}")
            print(f"service:  {data['suspected_service']}")

    print("=" * 80)
    if failed:
        print(f"DEMO FAILED: {failed} case(s) failed.")
        raise SystemExit(1)

    print("ALL DEMO CASES PASSED")


if __name__ == "__main__":
    demo()
