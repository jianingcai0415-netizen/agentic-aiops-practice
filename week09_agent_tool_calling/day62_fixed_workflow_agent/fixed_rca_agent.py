import argparse
import importlib.util
import json
import os
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent

DAY58_METRICS_TOOL = WEEK_DIR / "day58_metrics_tool" / "query_metrics.py"
DAY59_LOGS_TOOL = WEEK_DIR / "day59_logs_tool" / "query_logs.py"
DAY60_DEPLOYMENTS_TOOL = WEEK_DIR / "day60_deployments_tool" / "query_deployments.py"
DAY61_DEPENDENCY_TOOL = WEEK_DIR / "day61_dependency_tool" / "query_dependencies.py"

DEFAULT_ALERT = BASE_DIR / "day62_alert.json"
DEFAULT_OUTPUT = BASE_DIR / "day62_rca_report.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_module(module_name: str, path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Required tool file not found: {path}")

    spec = importlib.util.spec_from_file_location(module_name, path)
    # 不会执行代码，只是根据文件路径和你想给它起的名字（module_name），在内存里生成一个 ModuleSpec（模块规格）对象
    if (
        spec is None or spec.loader is None
    ):  # 如果文件后缀不对、文件损坏，或者是无法被加载，spec 或者 spec.loader 就会是 None
        raise RuntimeError(f"Cannot load module from: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def format_time(value: datetime) -> str:
    return value.isoformat()


def derive_time_windows(alert_time: datetime) -> dict[str, dict[str, str]]:
    return {
        "metrics": {
            "start": format_time(alert_time - timedelta(minutes=5)),
            "end": format_time(alert_time + timedelta(minutes=5)),
        },
        "logs": {
            "start": format_time(alert_time - timedelta(minutes=5)),
            "end": format_time(alert_time + timedelta(minutes=5)),
        },
        "deployments": {
            "start": format_time(alert_time - timedelta(hours=24)),
            "end": format_time(alert_time + timedelta(minutes=5)),
        },
    }


def safe_tool_call(tool_name: str, func, **kwargs) -> dict[str, Any]:
    # func：一个可调用对象（即函数名）。不加括号，传的是函数本身，而不是函数的执行结果
    # **kwargs：这是 Python 中非常经典的“关键字参数打包”语法。它的本质是：把外面传进来的所有 key=value 形式的参数，封装成一个字典
    try:
        result = func(**kwargs)
        if isinstance(result, dict):
            return result

        return {
            "tool_name": tool_name,
            "status": "error",
            "error_type": "invalid_tool_return",
            "message": "Tool returned non-dict result.",
            "raw_result": str(result),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "tool_name": tool_name,
            "status": "error",
            "error_type": type(exc).__name__,
            "message": str(exc),
        }


def get_downstream_services(topology_result: dict[str, Any]) -> list[str]:
    graph_summary = topology_result.get("graph_summary", {})
    downstream_names = graph_summary.get("downstream_names", [])

    if isinstance(downstream_names, list):
        return [str(name) for name in downstream_names]

    return []


def unique_keep_order(values: list[str]) -> list[str]:
    seen = set()
    result = []

    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)

    return result


def collect_evidence(
    alert: dict[str, Any], max_candidate_services: int
) -> dict[str, Any]:
    metrics_module = load_module("day58_query_metrics", DAY58_METRICS_TOOL)
    logs_module = load_module("day59_query_logs", DAY59_LOGS_TOOL)
    deployments_module = load_module("day60_query_deployments", DAY60_DEPLOYMENTS_TOOL)
    dependency_module = load_module("day61_query_dependencies", DAY61_DEPENDENCY_TOOL)

    alert_service = str(alert["service"])
    alert_time = parse_time(str(alert["starts_at"]))
    windows = derive_time_windows(alert_time)

    topology = safe_tool_call(
        "query_dependencies",
        dependency_module.query_dependencies,
        service=alert_service,
    )

    downstream_services = get_downstream_services(topology)
    candidate_services = unique_keep_order([alert_service] + downstream_services)[
        :max_candidate_services
    ]

    metrics_results = {}
    deployment_results = {}
    log_results = {}

    for service in candidate_services:
        metrics_results[service] = safe_tool_call(
            "query_metrics",
            metrics_module.query_metrics,
            service=service,
            start=windows["metrics"]["start"],
            end=windows["metrics"]["end"],
        )

        deployment_results[service] = safe_tool_call(
            "query_deployments",
            deployments_module.query_deployments,
            service=service,
            start=windows["deployments"]["start"],
            end=windows["deployments"]["end"],
            alert_time=str(alert["starts_at"]),
        )

        log_results[service] = safe_tool_call(
            "query_logs",
            logs_module.query_logs,
            service=service,
            start=windows["logs"]["start"],
            end=windows["logs"]["end"],
            keyword=None,
            level="ERROR",
        )

    return {
        "alert": alert,
        "time_windows": windows,
        "candidate_services": candidate_services,
        "evidence": {
            "topology": topology,
            "metrics": metrics_results,
            "deployments": deployment_results,
            "logs": log_results,
        },
    }


def find_high_risk_deployments(evidence_chain: dict[str, Any]) -> list[dict[str, Any]]:
    results = []

    deployments_by_service = evidence_chain["evidence"]["deployments"]

    for service, deployment_result in deployments_by_service.items():
        for deployment in deployment_result.get("deployments", []):
            causality = deployment.get("causality_hint", {})
            if causality.get("level") in {"high", "medium"}:
                results.append(
                    {
                        "service": service,
                        "version": deployment.get("version"),
                        "git_commit": deployment.get("git_commit"),
                        "deploy_end_time": deployment.get("deploy_end_time"),
                        "causality_hint": causality,
                        "rollback_version": deployment.get("rollback_version"),
                    }
                )

    return results


def find_top_log_errors(evidence_chain: dict[str, Any]) -> list[dict[str, Any]]:
    errors = []

    logs_by_service = evidence_chain["evidence"]["logs"]

    for service, log_result in logs_by_service.items():
        for item in log_result.get("top_errors", []):
            errors.append(
                {
                    "service": service,
                    "error_signature": item.get("error_signature"),
                    "count": item.get("count"),
                    "last_seen": item.get("last_seen"),
                    "sample_log": item.get("sample_log"),
                }
            )

    return sorted(errors, key=lambda item: item.get("count") or 0, reverse=True)


def build_template_report(evidence_chain: dict[str, Any]) -> dict[str, Any]:
    alert = evidence_chain["alert"]
    high_risk_deployments = find_high_risk_deployments(evidence_chain)
    top_log_errors = find_top_log_errors(evidence_chain)

    suspected_services = []

    if high_risk_deployments:
        suspected_services.append(high_risk_deployments[0]["service"])

    if top_log_errors:
        suspected_services.append(top_log_errors[0]["service"])

    suspected_services = unique_keep_order(suspected_services)

    if not suspected_services:
        suspected_services = [alert["service"]]

    evidence_summary = []

    if high_risk_deployments:
        deployment = high_risk_deployments[0]
        evidence_summary.append(
            {
                "type": "deployment",
                "service": deployment["service"],
                "detail": (
                    f"{deployment['service']} deployed {deployment['version']} "
                    f"at {deployment['deploy_end_time']}; "
                    f"causality={deployment['causality_hint']['level']}"
                ),
            }
        )

    if top_log_errors:
        error = top_log_errors[0]
        evidence_summary.append(
            {
                "type": "log",
                "service": error["service"],
                "detail": error["error_signature"],
                "count": error["count"],
            }
        )

    if not evidence_summary:
        evidence_summary.append(
            {
                "type": "insufficient_evidence",
                "detail": "No high-risk deployment or top error log was found.",
            }
        )

    return {
        "report_status": "ok",
        "agent_type": "fixed_workflow_agent",
        "alert_summary": {
            "alert_name": alert.get("alert_name"),
            "service": alert.get("service"),
            "severity": alert.get("severity"),
            "starts_at": alert.get("starts_at"),
            "metric": alert.get("metric"),
            "value": alert.get("value"),
            "threshold": alert.get("threshold"),
        },
        "suspected_services": suspected_services,
        "root_cause_hypothesis": build_root_cause_text(
            high_risk_deployments=high_risk_deployments,
            top_log_errors=top_log_errors,
            alert_service=str(alert.get("service")),
        ),
        "evidence_summary": evidence_summary,
        "next_steps": build_next_steps(
            high_risk_deployments=high_risk_deployments,
            top_log_errors=top_log_errors,
        ),
        "safe_to_auto_recover": False,
        "need_human_review": True,
    }


def build_root_cause_text(
    high_risk_deployments: list[dict[str, Any]],
    top_log_errors: list[dict[str, Any]],
    alert_service: str,
) -> str:
    if high_risk_deployments and top_log_errors:
        deployment = high_risk_deployments[0]
        error = top_log_errors[0]
        return (
            f"{alert_service} alert may be caused by {deployment['service']} "
            f"deployment {deployment['version']} and correlated high-frequency error "
            f"{error['error_signature']}."
        )

    if high_risk_deployments:
        deployment = high_risk_deployments[0]
        return (
            f"{alert_service} alert is temporally correlated with "
            f"{deployment['service']} deployment {deployment['version']}."
        )

    if top_log_errors:
        error = top_log_errors[0]
        return (
            f"{alert_service} alert is correlated with high-frequency error "
            f"{error['error_signature']} from {error['service']}."
        )

    return "Evidence is insufficient. Continue querying metrics, logs, deployments, and dependencies."


def build_next_steps(
    high_risk_deployments: list[dict[str, Any]],
    top_log_errors: list[dict[str, Any]],
) -> list[str]:
    steps = [
        "Check full trace for the affected request path.",
        "Compare metrics between alert service and downstream dependencies.",
    ]

    if high_risk_deployments:
        deployment = high_risk_deployments[0]
        steps.append(
            f"Review deployment {deployment['version']} commit={deployment['git_commit']}."
        )
        steps.append(
            f"Prepare rollback plan to {deployment['rollback_version']} if evidence is confirmed."
        )

    if top_log_errors:
        error = top_log_errors[0]
        steps.append(
            f"Inspect representative log sample for {error['error_signature']}."
        )

    return steps


def build_llm_prompt(evidence_chain: dict[str, Any]) -> str:
    return f"""
你是一个资深 SRE 与 Agentic AIOps 诊断助手。

你将收到一个固定流程 Agent 收集到的完整证据包，包括：
1. 告警 alert
2. 服务拓扑 topology
3. 指标 metrics
4. 发布记录 deployments
5. 错误日志 logs

要求：
- 只能基于证据包推理，不能编造不存在的服务、日志、发布记录或命令。
- 必须输出合法 JSON，不要 Markdown。
- 如果证据不足，明确写 evidence_insufficient。
- 不要建议自动重启、删除、强制回滚等高危动作，只能建议人工确认或准备回滚方案。

输出 JSON Schema：
{{
  "summary": "故障摘要",
  "suspected_service": "最可疑服务",
  "root_cause_hypothesis": "根因假设",
  "evidence": [
    {{
      "type": "metric | log | deployment | topology",
      "detail": "引用证据细节"
    }}
  ],
  "potential_impact": "可能业务影响",
  "next_steps": ["下一步检查建议"],
  "confidence": "low | medium | high",
  "safe_to_auto_recover": false
}}

证据包：
{json.dumps(evidence_chain, ensure_ascii=False, indent=2)}
""".strip()


def extract_json_object(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return {
            "parse_status": "error",
            "message": "No JSON object found in LLM output.",
            "raw_output": text,
        }

    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        return {
            "parse_status": "error",
            "message": str(exc),
            "raw_output": text,
        }


def call_openai_compatible_llm(
    prompt: str,
    api_key: str,
    base_url: str,
    model: str,
    max_tokens: int,
) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/chat/completions"

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a precise AIOps RCA assistant. Output JSON only.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }

    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        response_data = json.loads(response.read().decode("utf-8"))

    content = response_data["choices"][0]["message"]["content"]
    parsed = extract_json_object(content)

    return {
        "report_status": "ok" if "parse_status" not in parsed else "error",
        "provider": "openai-compatible",
        "model": model,
        "diagnosis": parsed,
        "raw_llm_output": content,
        "usage": response_data.get("usage"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run fixed workflow AIOps RCA Agent.")
    parser.add_argument("--alert", type=Path, default=DEFAULT_ALERT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--provider",
        choices=["template", "openai-compatible"],
        default="template",
    )
    parser.add_argument("--api-key-env", default="LLM_API_KEY")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=2500)
    parser.add_argument("--max-candidate-services", type=int, default=3)

    args = parser.parse_args()

    alert = load_json(args.alert)
    evidence_chain = collect_evidence(
        alert=alert,
        max_candidate_services=args.max_candidate_services,
    )

    if args.provider == "template":
        diagnosis = build_template_report(evidence_chain)
        final_report = {
            "report_status": "ok",
            "provider": "template",
            "diagnosis": diagnosis,
            "evidence_chain": evidence_chain,
        }
    else:
        api_key = os.getenv(args.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Missing API key environment variable: {args.api_key_env}"
            )
        if not args.model:
            raise RuntimeError("--model is required when provider is openai-compatible")

        prompt = build_llm_prompt(evidence_chain)
        llm_report = call_openai_compatible_llm(
            prompt=prompt,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            max_tokens=args.max_tokens,
        )
        final_report = {
            **llm_report,
            "evidence_chain": evidence_chain,
        }

    save_json(args.output, final_report)
    print(json.dumps(final_report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
