import argparse
import importlib.util
import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# urllib.request：提供打开 URL 的功能（比如 urlopen）。它可以用来发送 GET/POST 请求，读取网页或 API 数据。
# urllib.error：专门定义 urllib 在请求失败时抛出的异常，比如 URLError（网络不可达）或 HTTPError（服务器返回 404/500）
# Callable 是 Python 类型注解（Type Hints） 里的一个“占位符”,它代表 “任何一个可以被调用的东西”，比如普通函数、类方法、或者定义了 __call__ 的对象。
# importlib.util 提供了 “动态加载 Python 模块” 的能力,
# 允许你在程序运行时，根据文件路径去加载一个 .py 文件，就像你平时 import 它一样，但不需要提前知道它的名字
# 如果你的项目有“插件系统”，用户可以在指定文件夹里放一个自定义的 my_parser.py，
# 你的主程序用 importlib.util 去动态读取并执行它，而不用硬编码 from my_parser import ...
BASE_DIR = Path(__file__).resolve().parent  # .resolve()：解析为绝对路径
WEEK_DIR = BASE_DIR.parent

DEFAULT_ALERT_PATH = WEEK_DIR / "day51_alert_schema" / "alert.json"
DEFAULT_METRICS_PATH = WEEK_DIR / "day52_prompt_template" / "metrics_summary.json"
DEFAULT_LOGS_PATH = WEEK_DIR / "day52_prompt_template" / "log_snippets.json"
DEFAULT_OUTPUT_PATH = BASE_DIR / "report.json"
DAY53_PARSER_PATH = WEEK_DIR / "day53_structured_output_parser" / "parse_llm_output.py"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_day53_parser() -> Callable[[str], dict[str, Any]]:
    # Callable[[str], dict[str, Any]]：说明这个函数的返回值是一个函数，
    # 这个被返回的函数接收一个字符串，返回一个字典（这正是 parse_llm_json 的签名）
    """Load parse_llm_json() from Day53 without requiring package setup."""
    if not DAY53_PARSER_PATH.exists():
        raise FileNotFoundError(f"Day53 parser not found: {DAY53_PARSER_PATH}")

    spec = importlib.util.spec_from_file_location(
        # spec_from_file_location 会读取目标文件的路径，生成一个 ModuleSpec 对象。这个对象记录了“这个文件要加载成什么名字”、“在哪找”等元信息
        "day53_parse_llm_output",
        DAY53_PARSER_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to create import spec for Day53 parser.")

    module = importlib.util.module_from_spec(spec)
    # 根据你传入的 spec（模块规格蓝图），在内存中创建一个全新的、空的、还没有执行任何代码的 Python 模块对象（types.ModuleType）
    spec.loader.exec_module(module)
    # loader 会去硬盘读取 DAY53_PARSER_PATH 这个文件里的全部代码，并逐行执行。当执行到 def parse_llm_json(...): 时，
    # 这个函数定义就会被放入刚刚创建的空模块 module 中。执行完毕后，module 就变成了和正常导入的模块一样丰富

    return module.parse_llm_json


def dump_for_prompt(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def build_llm_prompt(
    alert: dict[str, Any],
    metrics: dict[str, Any],
    logs: dict[str, Any],
) -> str:
    """
    Build the real LLM prompt.

    Day52 teaches prompt templating; Day54 uses a compact built-in prompt so the
    CLI remains self-contained and easier to call from automation.
    """
    output_schema = {
        "summary": "Short incident summary.",
        "severity": "critical | warning | info",
        "suspected_service": "Most suspicious service, or unknown.",
        "root_cause_hypothesis": "Evidence-based hypothesis, or evidence_insufficient.",
        "potential_impact": "Likely user or business impact.",
        "evidence": [
            {
                "type": "alert | metric | log",
                "detail": "Concrete evidence from the input.",
            }
        ],
        "next_steps": [
            "Safe check action 1.",
            "Safe check action 2.",
        ],
        "confidence": "low | medium | high",
        "need_more_info": True,
        "safe_to_auto_recover": False,
    }

    return f"""
You are a senior SRE and Agentic AIOps diagnosis assistant.

Task:
Summarize the alert, estimate potential impact, identify the most suspicious
service, and suggest safe next checks.

Rules:
1. Use only the evidence provided below.
2. Do not invent services, metrics, logs, commands, or root causes.
3. If evidence is insufficient, say evidence_insufficient.
4. Do not recommend destructive operations or production recovery without human approval.
5. Output exactly one valid JSON object.
6. Do not wrap the JSON in Markdown code fences.
7. Do not add any explanation before or after the JSON.

Required output JSON schema:
{dump_for_prompt(output_schema)}

Alert JSON:
{dump_for_prompt(alert)}

Metrics summary:
{dump_for_prompt(metrics)}

Log snippets:
{dump_for_prompt(logs)}
""".strip()


def mock_llm_response(
    alert: dict[str, Any],
    metrics: dict[str, Any],
    logs: dict[str, Any],
    mode: str,
) -> str:
    service = alert.get("service", "unknown")
    severity = alert.get("severity", "warning")
    top_errors = logs.get("top_errors", [])
    matched_logs = logs.get("matched_logs", [])

    suspected_service = service
    root_cause = "evidence_insufficient"

    if top_errors:
        suspected_service = top_errors[0].get("service", service)
        root_cause = top_errors[0].get("error_signature", "unknown_top_error")
    elif matched_logs:
        suspected_service = matched_logs[0].get("service", service)
        root_cause = matched_logs[0].get("message", "unknown_log_evidence")

    result = {
        "summary": f"{service} alert is firing: {alert.get('alert_name', 'unknown alert')}.",
        "severity": severity,
        "suspected_service": suspected_service,
        "root_cause_hypothesis": root_cause,
        "potential_impact": (
            "Users may experience slow or failed order creation if this alert continues."
        ),
        "evidence": [
            {
                "type": "alert",
                "detail": (
                    f"{alert.get('metric')}={alert.get('value')} exceeded "
                    f"threshold={alert.get('threshold')}"
                ),
            },
            {
                "type": "log",
                "detail": root_cause,
            },
        ],
        "next_steps": [
            "Check Service B inventory database connectivity.",
            "Query logs by trace_id around alert starts_at.",
            "Compare current P95 latency with the normal baseline.",
        ],
        "confidence": "high" if top_errors else "medium",
        "need_more_info": False if top_errors else True,
        "safe_to_auto_recover": False,
    }

    clean_json = json.dumps(result, ensure_ascii=False, indent=2)

    if mode == "clean":
        return clean_json

    if mode == "markdown":
        return "```json\n" + clean_json + "\n```"

    if mode == "chatter":
        return "Here is the diagnosis:\n" + clean_json + "\nPlease review it."

    if mode == "broken":
        return clean_json[: len(clean_json) // 2]

    if mode == "missing_fields":
        incomplete = {
            "summary": result["summary"],
            "severity": result["severity"],
            "suspected_service": result["suspected_service"],
        }
        return json.dumps(incomplete, ensure_ascii=False, indent=2)

    raise ValueError(f"Unsupported mock mode: {mode}")


def chat_completions_url(base_url: str) -> str:
    base_url = base_url.rstrip("/")
    # rstrip（Right Strip，右修剪） 方法。它会从字符串的最右边开始检查，如果遇到字符 /（斜杠），就把它切掉。它会一直切到最后一个字符不是 / 为止。
    if base_url.endswith("/chat/completions"):
        return base_url
    return f"{base_url}/chat/completions"


def call_openai_compatible_llm(
    prompt: str,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout_seconds: float,
    json_mode: bool,
) -> tuple[str, dict[str, Any]]:
    url = chat_completions_url(base_url)
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a careful AIOps assistant. Return only valid JSON."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url=url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"LLM HTTP error {error.code} from {url}: {error_body}"
        ) from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Failed to call LLM endpoint {url}: {error}") from error

    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError(
            "LLM response did not match expected chat completions shape: "
            + json.dumps(response_data, ensure_ascii=False)
        ) from error

    metadata = {
        "provider": "openai-compatible",
        "base_url": base_url,
        "model": model,
        "usage": response_data.get("usage"),
        "response_id": response_data.get("id"),
    }
    return content, metadata


# 调用大模型（OpenAI / Ollama 等）因为网络超时、API Key 错误、或服务端 500 错误而崩溃时，
# 系统不能直接抛出异常让整个 CLI 工具挂掉，而是“捏造”一份结构完整的“报错报告”返回给上层
def build_llm_call_error_report(
    alert: dict[str, Any],
    metrics: dict[str, Any],
    logs: dict[str, Any],
    prompt: str,
    error_message: str,
    provider_metadata: dict[
        str, Any
    ],  # LLM 提供商返回的额外元数据（如用了哪个模型、消耗了多少 Token、重试次数）
) -> dict[str, Any]:
    return {
        "report_status": "error",
        "generated_at": now_iso(),
        "source": {
            "alert_name": alert.get("alert_name"),
            "service": alert.get("service"),
            "severity": alert.get("severity"),
            "starts_at": alert.get("starts_at"),
        },
        "diagnosis": {
            "summary": "LLM call failed before a diagnosis could be generated.",
            "potential_impact": "Unknown. Human review is required.",
            "suggested_next_steps": [
                "Check LLM_API_KEY or OPENAI_API_KEY.",
                "Check LLM_BASE_URL and LLM_MODEL.",
                "Retry with --provider mock to verify local parsing pipeline.",
            ],
            "suspected_service": "unknown",
            "root_cause_hypothesis": "llm_call_failed",
            "confidence": "low",
            "need_more_info": True,
            "safe_to_auto_recover": False,
        },
        "evidence": {  # 把原本要喂给 LLM 的数据，原封不动地贴在报告里
            "metrics_summary": metrics,
            "log_snippets": logs,
        },
        "llm_debug": {
            "provider_metadata": provider_metadata,
            "call_error": error_message,
            "prompt_preview": prompt,
        },
    }


def normalize_report(
    alert: dict[str, Any],
    metrics: dict[str, Any],
    logs: dict[str, Any],
    prompt: str,
    raw_llm_output: str,
    parsed_result: dict[str, Any],  # parse_llm_json 的解析结果
    provider_metadata: dict[str, Any],
) -> dict[str, Any]:
    if parsed_result.get("status") == "ok":
        data = parsed_result["data"]
        next_steps = data.get("suggested_next_steps", data.get("next_steps", []))
        # 不管 AI 返回的是 suggested_next_steps（新版本）还是 next_steps（旧版本），都能正常读取，防止因 Schema 微调导致解析失败

        return {
            "report_status": "ok",
            "generated_at": now_iso(),
            "source": {
                "alert_name": alert.get("alert_name"),
                "service": alert.get("service"),
                "severity": alert.get("severity"),
                "starts_at": alert.get("starts_at"),
                "metric": alert.get("metric"),
                "value": alert.get("value"),
                "threshold": alert.get("threshold"),
            },
            "diagnosis": {
                "summary": data.get("summary"),
                "potential_impact": data.get(
                    "potential_impact", "Not provided by model."
                ),
                "suggested_next_steps": next_steps,
                "suspected_service": data.get("suspected_service"),
                "root_cause_hypothesis": data.get("root_cause_hypothesis"),
                "confidence": data.get("confidence"),
                "need_more_info": data.get("need_more_info"),
                "safe_to_auto_recover": data.get("safe_to_auto_recover"),
            },
            "evidence": {
                "metrics_summary": metrics,
                "log_snippets": logs,
                "model_evidence": data.get("evidence", []),
            },
            "llm_debug": {
                "parse_status": parsed_result.get("status"),
                "provider_metadata": provider_metadata,
                "prompt_preview": prompt,
                "raw_llm_output": raw_llm_output,
            },
        }

    return {
        "report_status": "error",
        "generated_at": now_iso(),
        "source": {
            "alert_name": alert.get("alert_name"),
            "service": alert.get("service"),
            "severity": alert.get("severity"),
            "starts_at": alert.get("starts_at"),
        },
        "diagnosis": {
            "summary": "LLM output could not be parsed into a valid diagnosis report.",
            "potential_impact": "Unknown. Human review is required.",
            "suggested_next_steps": [
                "Inspect raw_llm_output.",
                "Use retry_instruction to ask the model for valid JSON again.",
                "Fallback to manual incident review if retry still fails.",
            ],
            "suspected_service": "unknown",
            "root_cause_hypothesis": "evidence_insufficient",
            "confidence": "low",
            "need_more_info": True,
            "safe_to_auto_recover": False,
        },
        "evidence": {
            "metrics_summary": metrics,
            "log_snippets": logs,
        },
        "llm_debug": {
            "parse_status": parsed_result.get("status"),
            "parse_stage": parsed_result.get("stage"),
            "parse_message": parsed_result.get("message"),
            "retry_instruction": parsed_result.get("retry_instruction"),
            "provider_metadata": provider_metadata,
            "prompt_preview": prompt,
            "raw_llm_output": raw_llm_output,
        },
    }


def print_report_summary(report: dict[str, Any], output_path: Path) -> None:
    diagnosis = report["diagnosis"]

    print("=" * 80)
    print("Alert Summary CLI Result")
    print("=" * 80)
    print(f"report_status     : {report['report_status']}")
    print(f"summary           : {diagnosis['summary']}")
    print(f"suspected_service : {diagnosis['suspected_service']}")
    print(f"confidence        : {diagnosis['confidence']}")
    print(f"need_more_info    : {diagnosis['need_more_info']}")
    print(f"safe_to_recover   : {diagnosis['safe_to_auto_recover']}")
    print(f"output            : {output_path}")


def resolve_api_key(api_key_env: str) -> str | None:
    return os.getenv(api_key_env) or os.getenv("OPENAI_API_KEY")


# os.getenv(api_key_env):去操作系统的环境变量列表里，查找名为 key 的变量


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a structured AIOps alert diagnosis report."
    )
    parser.add_argument(
        "--alert",
        type=Path,
        default=DEFAULT_ALERT_PATH,
        help="Path to Day51 alert.json.",
    )
    parser.add_argument(
        "--metrics",
        type=Path,
        default=DEFAULT_METRICS_PATH,
        help="Path to Day52 metrics_summary.json.",
    )
    parser.add_argument(
        "--logs",
        type=Path,
        default=DEFAULT_LOGS_PATH,
        help="Path to Day52 log_snippets.json.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to output report.json.",
    )
    parser.add_argument(
        "--provider",
        choices=["mock", "openai-compatible"],
        default="mock",
        help="Use mock output or call a real OpenAI-compatible chat completions API.",
    )
    parser.add_argument(
        "--mock-mode",
        choices=["clean", "markdown", "chatter", "broken", "missing_fields"],
        default="clean",
        help="Simulate different LLM output styles when --provider mock.",
    )
    parser.add_argument(
        "--api-key-env",
        default="LLM_API_KEY",
        help="Environment variable name containing the API key.",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        help="OpenAI-compatible base URL. Default reads LLM_BASE_URL or uses OpenAI.",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("LLM_MODEL"),
        help="Model name. Can also be set by LLM_MODEL.",
    )
    parser.add_argument(  # 控制模型回答的创造性（随机性）程度
        "--temperature",
        type=float,
        default=0.2,
        help="LLM sampling temperature.",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=8000,
        help="Maximum output tokens for the LLM response.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="HTTP timeout in seconds for real LLM calls.",
    )
    parser.add_argument(
        "--disable-json-mode",  # 禁用json模式
        action="store_true",
        help="Disable response_format=json_object for providers that do not support it.",
    )

    args = parser.parse_args()

    alert = load_json(args.alert)
    metrics = load_json(args.metrics)
    logs = load_json(args.logs)
    parse_llm_json = load_day53_parser()
    prompt = build_llm_prompt(alert, metrics, logs)

    provider_metadata: dict[str, Any] = {
        "provider": args.provider,
    }

    if args.provider == "mock":
        raw_llm_output = mock_llm_response(
            alert=alert,
            metrics=metrics,
            logs=logs,
            mode=args.mock_mode,
        )
        provider_metadata["mock_mode"] = args.mock_mode

        parsed_result = parse_llm_json(raw_llm_output)
        report = normalize_report(
            alert=alert,
            metrics=metrics,
            logs=logs,
            prompt=prompt,
            raw_llm_output=raw_llm_output,
            parsed_result=parsed_result,
            provider_metadata=provider_metadata,
        )

    else:
        api_key = resolve_api_key(args.api_key_env)
        if not api_key:
            report = build_llm_call_error_report(
                alert=alert,
                metrics=metrics,
                logs=logs,
                prompt=prompt,
                error_message=(
                    f"Missing API key. Set {args.api_key_env} or OPENAI_API_KEY."
                ),
                provider_metadata={
                    "provider": args.provider,
                    "base_url": args.base_url,
                    "model": args.model,
                    "api_key_env": args.api_key_env,
                },
            )
        elif not args.model:
            report = build_llm_call_error_report(
                alert=alert,
                metrics=metrics,
                logs=logs,
                prompt=prompt,
                error_message="Missing model. Set --model or LLM_MODEL.",
                provider_metadata={
                    "provider": args.provider,
                    "base_url": args.base_url,
                    "api_key_env": args.api_key_env,
                },
            )
        else:
            try:
                raw_llm_output, provider_metadata = call_openai_compatible_llm(
                    prompt=prompt,
                    api_key=api_key,
                    base_url=args.base_url,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    timeout_seconds=args.timeout,
                    json_mode=not args.disable_json_mode,
                )
                parsed_result = parse_llm_json(raw_llm_output)
                report = normalize_report(
                    alert=alert,
                    metrics=metrics,
                    logs=logs,
                    prompt=prompt,
                    raw_llm_output=raw_llm_output,
                    parsed_result=parsed_result,
                    provider_metadata=provider_metadata,
                )
            except RuntimeError as error:
                report = build_llm_call_error_report(
                    alert=alert,
                    metrics=metrics,
                    logs=logs,
                    prompt=prompt,
                    error_message=str(error),
                    provider_metadata={
                        "provider": args.provider,
                        "base_url": args.base_url,
                        "model": args.model,
                        "api_key_env": args.api_key_env,
                    },
                )

    save_json(args.output, report)
    print_report_summary(report, args.output)


if __name__ == "__main__":
    main()
