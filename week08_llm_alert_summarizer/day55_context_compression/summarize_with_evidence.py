import argparse
import importlib.util
import json
import os
from pathlib import Path
from typing import Any

import compress_log_context as compressor

BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent

DAY54_PATH = WEEK_DIR / "day54_alert_summary_cli" / "summarize_alert.py"
DEFAULT_ALERT = compressor.DEFAULT_ALERT
DEFAULT_METRICS = BASE_DIR / "day55_metrics_summary.json"
DEFAULT_LOG_EVIDENCE = BASE_DIR / "compressed_log_evidence.json"
DEFAULT_OUTPUT = BASE_DIR / "report_with_evidence.json"
DEFAULT_LOG_DIR = compressor.DEFAULT_LOG_DIR


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_day54_module():
    spec = importlib.util.spec_from_file_location("day54_summarize_alert", DAY54_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load Day54 summarize_alert.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_or_build_log_evidence(
    evidence_path: Path,
    alert_path: Path,
    log_dir: Path,
    minutes_before: int,
    minutes_after: int,
    top_n: int,
    refresh: bool,
    auto_compress: bool,
) -> dict[str, Any]:
    if evidence_path.exists() and not refresh:
        return load_json(evidence_path)

    if not auto_compress:
        raise FileNotFoundError(
            f"Log evidence file not found or refresh requested: {evidence_path}. "
            "Run compress_log_context.py first, or remove --no-auto-compress."
        )

    alert = load_json(alert_path)
    records = compressor.load_jsonl_logs(log_dir)
    evidence = compressor.build_compressed_context(
        alert=alert,
        records=records,
        minutes_before=minutes_before,
        minutes_after=minutes_after,
        top_n=top_n,
    )
    save_json(evidence_path, evidence)
    return evidence


def dump(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def build_grounded_prompt(
    alert: dict[str, Any],
    metrics: dict[str, Any],
    log_evidence: dict[str, Any],
) -> str:
    output_schema = {
        "summary": "50字以内的故障摘要",
        "severity": "critical | warning | info",
        "suspected_service": "最可疑服务；证据不足则 unknown",
        "root_cause_hypothesis": "必须基于日志证据；证据不足则 evidence_insufficient",
        "potential_impact": "可能业务影响",
        "evidence": [
            {
                "type": "log",
                "detail": "必须引用输入中的 example_message 或 error_signature",
                "evidence_id": "例如 log_top_1",
                "why_it_matters": "解释这条证据为什么支持判断",
            }
        ],
        "next_steps": [
            "安全检查动作1",
            "安全检查动作2",
        ],
        "confidence": "low | medium | high",
        "need_more_info": True,
        "safe_to_auto_recover": False,
    }

    return f"""
你是资深 SRE 与 Agentic AIOps 诊断助手。

任务：
根据告警、指标摘要、压缩后的 Top N 错误日志证据，生成结构化诊断报告。

强约束：
1. 只能基于输入证据判断，不能编造服务名、IP、命令、Trace、数据库或根因。
2. 如果日志证据为空，root_cause_hypothesis 必须写 evidence_insufficient。
3. root_cause_hypothesis 必须被 evidence 支撑。
4. evidence 中必须引用 log_evidence.top_errors 里的 evidence_id。
5. evidence.detail 必须来自 example_message 或 error_signature，不能自己改写成新报错。
6. 不要建议自动重启、删除、回滚等高危动作。
7. 你必须且只能输出一个合法 JSON 对象，不要 Markdown，不要 ```json。

输出 JSON Schema：
{dump(output_schema)}

[告警 alert]
{dump(alert)}

[指标摘要 metrics]
{dump(metrics)}

[压缩日志证据 log_evidence]
{dump(log_evidence)}
""".strip()


def mock_grounded_response(alert: dict[str, Any], log_evidence: dict[str, Any]) -> str:
    top_errors = log_evidence.get("top_errors", [])
    if not top_errors:
        result = {
            "summary": "告警触发但缺少错误日志证据",
            "severity": alert.get("severity", "warning"),
            "suspected_service": "unknown",
            "root_cause_hypothesis": "evidence_insufficient",
            "potential_impact": "需要补充日志或 Trace 后才能评估业务影响",
            "evidence": [],
            "next_steps": ["扩大时间窗口重新检索日志", "按 trace_id 查询完整调用链"],
            "confidence": "low",
            "need_more_info": True,
            "safe_to_auto_recover": False,
        }
        return json.dumps(result, ensure_ascii=False)

    top = top_errors[0]
    result = {
        "summary": f"{alert.get('service')} 告警与高频错误日志相关",
        "severity": alert.get("severity", "warning"),
        "suspected_service": top.get("services", ["unknown"])[0],
        "root_cause_hypothesis": top.get("error_signature"),
        "potential_impact": "用户可能遇到接口失败、下单延迟或库存查询失败",
        "evidence": [
            {
                "type": "log",
                "detail": top.get("example_message") or top.get("error_signature"),
                "evidence_id": top.get("evidence_id"),
                "why_it_matters": f"该错误在窗口内出现 {top.get('count')} 次，属于高频主干异常。",
            }
        ],
        "next_steps": [
            "根据 example_trace_id 查询完整 Trace",
            "检查 suspected_service 的数据库连接、超时和下游依赖",
        ],
        "confidence": "medium",
        "need_more_info": False,
        "safe_to_auto_recover": False,
    }
    return json.dumps(result, ensure_ascii=False)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize alert with compressed log evidence."
    )
    parser.add_argument("--alert", type=Path, default=DEFAULT_ALERT)
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS)
    parser.add_argument("--log-evidence", type=Path, default=DEFAULT_LOG_EVIDENCE)
    parser.add_argument("--log-dir", type=Path, default=DEFAULT_LOG_DIR)
    parser.add_argument("--minutes-before", type=int, default=5)
    parser.add_argument("--minutes-after", type=int, default=5)
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--refresh-log-evidence", action="store_true")
    parser.add_argument("--no-auto-compress", action="store_true")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--provider", choices=["mock", "openai-compatible"], default="mock"
    )
    parser.add_argument("--api-key-env", default="LLM_API_KEY")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--model")
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=4000,
        help=(
            "Maximum completion tokens for the LLM response. "
            "Use a larger value for models that spend tokens on reasoning."
        ),
    )
    parser.add_argument("--disable-json-mode", action="store_true")
    args = parser.parse_args()

    day54 = load_day54_module()

    alert = load_json(args.alert)
    metrics = load_json(args.metrics)
    log_evidence = load_or_build_log_evidence(
        evidence_path=args.log_evidence,
        alert_path=args.alert,
        log_dir=args.log_dir,
        minutes_before=args.minutes_before,
        minutes_after=args.minutes_after,
        top_n=args.top,
        refresh=args.refresh_log_evidence,
        auto_compress=not args.no_auto_compress,
    )
    prompt = build_grounded_prompt(alert, metrics, log_evidence)
    api_key = os.getenv(args.api_key_env)
    if args.provider == "mock":
        raw_output = mock_grounded_response(alert, log_evidence)
        provider_metadata = {"provider": "mock"}
    else:
        if not api_key:
            raise RuntimeError(
                f"Missing API key environment variable: {args.api_key_env}"
            )
        if not args.model:
            raise RuntimeError("Missing model. Set --model when using real LLM API.")
        raw_output, provider_metadata = day54.call_openai_compatible_llm(
            prompt=prompt,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            temperature=0.1,
            max_tokens=args.max_tokens,
            timeout_seconds=60.0,
            json_mode=not args.disable_json_mode,
        )

    parse_llm_json = day54.load_day53_parser()
    parsed = parse_llm_json(raw_output)

    report = {
        "report_status": parsed.get("status"),
        "generated_from": {
            "alert": str(args.alert),
            "metrics": str(args.metrics),
            "log_evidence": str(args.log_evidence),
        },
        "provider_metadata": provider_metadata,
        "diagnosis": parsed.get("data"),
        "raw_llm_output": raw_output,
        "parse_error": parsed.get("message"),
    }

    save_json(args.output, report)
    print(f"Report saved to: {args.output}")


if __name__ == "__main__":
    main()
