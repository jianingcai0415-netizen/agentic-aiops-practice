import argparse
import importlib.util
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
WEEK10_DIR = BASE_DIR.parent
PROJECT_DIR = WEEK10_DIR.parent

DAY62_AGENT = (
    PROJECT_DIR
    / "week09_agent_tool_calling"
    / "day62_fixed_workflow_agent"
    / "fixed_rca_agent.py"
)

DAY67_VECTOR_SEARCH = WEEK10_DIR / "day67_vector_search" / "vector_search.py"

DEFAULT_ALERT = (
    PROJECT_DIR
    / "week09_agent_tool_calling"
    / "day62_fixed_workflow_agent"
    / "day62_alert.json"
)

DEFAULT_OUTPUT = BASE_DIR / "day68_rag_report.json"
DEFAULT_PROMPT_OUTPUT = BASE_DIR / "day68_prompt_preview.txt"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_module(module_name: str, path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Required module not found: {path}")

    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def collect_top_errors(evidence_chain: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    logs_by_service = evidence_chain.get("evidence", {}).get("logs", {})

    for service, log_result in logs_by_service.items():
        for item in log_result.get("top_errors", []):
            signature = item.get("error_signature")
            count = item.get("count")
            if signature:
                errors.append(f"{service}: {signature}, count={count}")

    return errors


def collect_deployment_hints(evidence_chain: dict[str, Any]) -> list[str]:
    hints: list[str] = []
    deployments_by_service = evidence_chain.get("evidence", {}).get("deployments", {})

    for service, result in deployments_by_service.items():
        for deploy in result.get("deployments", []):
            version = deploy.get("version")
            causality = deploy.get("causality_hint", {}).get("level")
            if version:
                hints.append(f"{service}: version={version}, causality={causality}")

    return hints


def build_rag_query(evidence_chain: dict[str, Any]) -> str:
    alert = evidence_chain["alert"]
    candidate_services = evidence_chain.get("candidate_services", [])
    top_errors = collect_top_errors(evidence_chain)
    deployment_hints = collect_deployment_hints(evidence_chain)

    return "\n".join(
        [
            f"alert_name: {alert.get('alert_name')}",
            f"service: {alert.get('service')}",
            f"severity: {alert.get('severity')}",
            f"metric: {alert.get('metric')}",
            f"value: {alert.get('value')}",
            f"threshold: {alert.get('threshold')}",
            f"candidate_services: {', '.join(candidate_services)}",
            f"top_errors: {' | '.join(top_errors)}",
            f"deployments: {' | '.join(deployment_hints)}",
        ]
    )


def summarize_similar_incidents(
    search_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}

    for item in search_results:
        metadata = item.get("metadata", {})
        doc_id = metadata.get("doc_id")
        if not doc_id:
            continue

        current = grouped.get(doc_id)
        if current is None:
            grouped[doc_id] = {
                "doc_id": doc_id,
                "title": metadata.get("title"),
                "score": item.get("score"),
                "services": metadata.get("services", []),
                "tags": metadata.get("tags", []),
                "matched_sections": [metadata.get("section")],
                "evidence_snippets": [item.get("text", "")[:240]],
            }
            continue

        current["score"] = max(current["score"], item.get("score", 0))
        section = metadata.get("section")
        if section and section not in current["matched_sections"]:
            current["matched_sections"].append(section)

        if len(current["evidence_snippets"]) < 2:
            current["evidence_snippets"].append(item.get("text", "")[:240])

    return sorted(
        grouped.values(),
        key=lambda item: item.get("score", 0),
        reverse=True,
    )


def build_history_context(similar_incidents: list[dict[str, Any]]) -> str:
    if not similar_incidents:
        return "没有检索到可参考的历史案例。"

    lines = [
        "注意：以下是历史案例，只能作为排障思路参考。",
        "不要把历史案例中的服务名、时间戳、IP、版本号直接当成当前事实。",
        "",
    ]

    for incident in similar_incidents:
        lines.append(f"- {incident['doc_id']} | {incident['title']}")
        lines.append(f"  score: {incident['score']:.4f}")
        lines.append(f"  services: {incident['services']}")
        lines.append(f"  tags: {incident['tags']}")
        lines.append(f"  matched_sections: {incident['matched_sections']}")
        lines.append(f"  snippets: {incident['evidence_snippets']}")
        lines.append("")

    return "\n".join(lines)


def build_rag_prompt(
    evidence_chain: dict[str, Any],
    similar_incidents: list[dict[str, Any]],
) -> str:
    return f"""
你是一个 Agentic AIOps RCA 诊断助手。

你将看到两类信息：

【当前案发现场】
这是当前真实告警和工具查询结果，是本次诊断的事实依据。

【历史参考案卷】
这是 RAG 向量检索召回的历史案例，只能作为排障思路参考。
禁止直接复制历史案例中的服务名、时间戳、IP、版本号。
最终结论必须优先服从当前案发现场证据。

输出必须是合法 JSON，必须包含 similar_incidents 字段。

输出 Schema：
{{
  "summary": "故障摘要",
  "suspected_service": "当前最可疑服务",
  "root_cause_hypothesis": "基于当前证据和历史案例的根因假设",
  "similar_incidents": [
    {{
      "doc_id": "历史案例 ID",
      "title": "历史案例标题",
      "reason": "为什么这个案例可参考"
    }}
  ],
  "evidence": ["必须引用当前证据"],
  "next_steps": ["建议检查项"],
  "confidence": "low | medium | high",
  "safe_to_auto_recover": false
}}

【当前案发现场】
{json.dumps(evidence_chain, ensure_ascii=False, indent=2)}

【历史参考案卷】
{build_history_context(similar_incidents)}
""".strip()


def build_rag_enhanced_report(
    base_report: dict[str, Any],
    similar_incidents: list[dict[str, Any]],
) -> dict[str, Any]:
    report = dict(base_report)
    report["agent_type"] = "rag_enhanced_fixed_workflow_agent"
    report["similar_incidents"] = similar_incidents

    if similar_incidents:
        top = similar_incidents[0]
        report["root_cause_hypothesis"] += (
            f" Historical RAG reference {top['doc_id']} ({top['title']}) "
            "suggests checking whether the current incident follows a similar failure pattern."
        )
        report["next_steps"].append(
            f"Compare current evidence with historical incident {top['doc_id']}: {top['title']}."
        )

    return report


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
                "content": (
                    "You are a precise Agentic AIOps RCA assistant. "
                    "Return JSON only."
                ),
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

    with urllib.request.urlopen(request, timeout=90) as response:
        response_data = json.loads(response.read().decode("utf-8"))

    content = response_data["choices"][0]["message"]["content"]
    parsed = extract_json_object(content)

    return {
        "report_status": "ok" if "parse_status" not in parsed else "error",
        "diagnosis": parsed,
        "raw_llm_output": content,
        "usage": response_data.get("usage"),
        "response_id": response_data.get("id"),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run Day68 RAG-enhanced AIOps Agent.")
    parser.add_argument("--alert", type=Path, default=DEFAULT_ALERT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--rebuild-index", action="store_true")
    parser.add_argument("--max-candidate-services", type=int, default=3)
    parser.add_argument(
        "--provider",
        choices=["template", "openai-compatible"],
        default="template",
        help="template 用于无 API 验证流程；openai-compatible 会真实调用 LLM。",
    )
    parser.add_argument("--api-key-env", default="LLM_API_KEY")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=1800)
    args = parser.parse_args()

    day62 = load_module("day62_fixed_agent", DAY62_AGENT)
    day67 = load_module("day67_vector_search", DAY67_VECTOR_SEARCH)

    alert = load_json(args.alert)

    evidence_chain = day62.collect_evidence(
        alert=alert,
        max_candidate_services=args.max_candidate_services,
    )

    rag_query = build_rag_query(evidence_chain)

    search_results = day67.search_similar_cases(
        query_text=rag_query,
        top_k=args.top_k,
        rebuild=args.rebuild_index,
    )

    similar_incidents = summarize_similar_incidents(search_results)

    prompt = build_rag_prompt(evidence_chain, similar_incidents)
    DEFAULT_PROMPT_OUTPUT.write_text(prompt, encoding="utf-8")

    if args.provider == "template":
        base_report = day62.build_template_report(evidence_chain)
        diagnosis = build_rag_enhanced_report(base_report, similar_incidents)
        llm_result = {
            "report_status": "ok",
            "llm_called": False,
            "diagnosis": diagnosis,
        }
    else:
        api_key = os.getenv(args.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Missing API key environment variable: {args.api_key_env}"
            )

        if not args.model:
            raise RuntimeError("--model is required when provider is openai-compatible")

        llm_result = call_openai_compatible_llm(
            prompt=prompt,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            max_tokens=args.max_tokens,
        )

        diagnosis = llm_result["diagnosis"]
        if isinstance(diagnosis, dict) and "similar_incidents" not in diagnosis:
            diagnosis["similar_incidents"] = [
                {
                    "doc_id": item.get("doc_id"),
                    "title": item.get("title"),
                    "score": item.get("score"),
                    "reason": "Filled by local RAG retriever because LLM output missed this field.",
                }
                for item in similar_incidents
            ]

    final_report = {
        "report_status": llm_result["report_status"],
        "provider": args.provider,
        "model": args.model,
        "llm_called": args.provider == "openai-compatible",
        "pipeline": [
            "collect_current_evidence",
            "build_rag_query",
            "vector_search_similar_incidents",
            "inject_history_context",
            "call_llm_or_template_fallback",
        ],
        "rag_query": rag_query,
        "diagnosis": llm_result["diagnosis"],
        "similar_incidents": similar_incidents,
        "evidence_chain": evidence_chain,
        "prompt_preview_path": str(DEFAULT_PROMPT_OUTPUT),
        "llm_metadata": {
            "usage": llm_result.get("usage"),
            "response_id": llm_result.get("response_id"),
        },
    }

    save_json(args.output, final_report)
    print(json.dumps(final_report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
