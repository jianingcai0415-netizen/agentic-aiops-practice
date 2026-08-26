import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

DEFAULT_SERVICE_A_URL = "http://127.0.0.1:8000/api/order"
DEFAULT_LOG_DIR = Path(__file__).parent.parent / "day47_trace_log_correlation" / "logs"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_logs(log_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []

    if not log_dir.exists():
        return records

    for log_file in sorted(log_dir.glob("*.jsonl")):
        with log_file.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.strip()
                if not line:
                    continue

                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue

                record["_log_file"] = log_file.name
                record["_line_number"] = line_number
                records.append(record)

    return records


def query_trace_logs(trace_id: str | None, log_dir: Path) -> list[dict[str, Any]]:
    if not trace_id:
        return []

    records = load_logs(log_dir)
    matched = [record for record in records if record.get("trace_id") == trace_id]
    return sorted(matched, key=lambda item: item.get("timestamp", ""))


def call_service(service_a_url: str, mode: str) -> dict[str, Any]:
    params: dict[str, str] = {}

    if mode == "slow":
        params["simulate_b_slow"] = "true"
    elif mode == "error":
        params["simulate_b_error"] = "true"

    start = time.perf_counter()

    try:
        response = requests.get(service_a_url, params=params, timeout=6.0)
        duration_ms = round((time.perf_counter() - start) * 1000, 3)

        try:
            body: dict[str, Any] = response.json()
        except ValueError:
            body = {"raw": response.text}

        return {
            "mode": mode,
            "request_url": response.url,
            "http_status": response.status_code,
            "client_duration_ms": duration_ms,
            "trace_id": body.get("trace_id"),
            "span_id": body.get("span_id"),
            "response_body": body,
            "request_error": None,
        }

    except requests.RequestException as exc:
        duration_ms = round((time.perf_counter() - start) * 1000, 3)

        return {
            "mode": mode,
            "request_url": service_a_url,
            "http_status": None,
            "client_duration_ms": duration_ms,
            "trace_id": None,
            "span_id": None,
            "response_body": {},
            "request_error": f"{type(exc).__name__}: {exc}",
        }


def status_code_as_int(value: Any) -> int | None:
    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def is_error_log(record: dict[str, Any]) -> bool:
    level = str(record.get("level", "")).upper()
    status_code = status_code_as_int(record.get("status_code"))

    return level == "ERROR" or (status_code is not None and status_code >= 500)


def markdown_cell(
    value: Any,
) -> (
    str
):  # 把任意值变成安全的 Markdown 表格单元格文本，防止 |（竖线）破坏表格结构，防止换行符撑爆格子
    if value is None:
        return "-"

    text = str(value)
    return text.replace("|", "\\|").replace("\n", " ")


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def build_log_table(records: list[dict[str, Any]]) -> str:
    if not records:
        return "没有查到与本次 trace_id 匹配的日志。"

    lines = [
        "| time | service | event | span_id | status | message |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for record in records:
        lines.append(
            "| "
            + " | ".join(
                [
                    markdown_cell(record.get("timestamp", ""))[:26],
                    markdown_cell(record.get("service")),
                    markdown_cell(record.get("event")),
                    markdown_cell(record.get("span_id")),
                    markdown_cell(record.get("status_code")),
                    markdown_cell(record.get("message")),
                ]
            )
            + " |"
        )

    return "\n".join(lines)


def infer_root_cause(trace_logs: list[dict[str, Any]], evidence: dict[str, Any]) -> str:
    events = {record.get("event") for record in trace_logs}
    services = {record.get("service") for record in trace_logs}

    if evidence.get("request_error"):
        return "Service A 无法被访问，优先检查 day47_service_a 是否已启动在 8000 端口。"

    if "inventory_db_lookup_failed" in events:
        return "根因倾向于 Service B 的库存数据库查询失败，Service A 是上游受影响服务。"

    if evidence["mode"] == "slow" and "service_b" in services:
        return (
            "根因倾向于 Service B 的库存查询变慢，导致 Service A 等待下游响应时间变长。"
        )

    if "order_failed" in events:
        return "Service A 订单失败，但需要继续结合 Service B 日志确认下游细节。"

    return "当前请求未发现明确错误，更像正常基线请求。"


def build_report(evidence: dict[str, Any], trace_logs: list[dict[str, Any]]) -> str:
    trace_id = evidence.get("trace_id")
    error_logs = [record for record in trace_logs if is_error_log(record)]
    root_cause = infer_root_cause(trace_logs, evidence)
    services = sorted(
        {str(record.get("service")) for record in trace_logs if record.get("service")}
    )
    events = sorted(
        {str(record.get("event")) for record in trace_logs if record.get("event")}
    )

    lines = [
        "# Day 48 - Metrics + Logs + Traces 联合排查报告",
        "",
        "## 1. 告警背景",
        "",
        "本次演练模拟 Service B 变慢或报错，并观察它如何影响上游 Service A。",
        "",
        f"- 演练时间：`{now_iso()}`",
        f"- 演练模式：`{evidence['mode']}`",
        f"- 请求地址：`{evidence['request_url']}`",
        f"- 客户端观测耗时：`{evidence['client_duration_ms']} ms`",
        f"- HTTP 状态码：`{evidence['http_status']}`",
        f"- trace_id：`{trace_id}`",
    ]

    if evidence.get("request_error"):
        lines.extend(  # extend 是 Python 列表（list）的一个内置方法。它的物理作用是：把一个可迭代对象（这里是列表）里的所有元素，逐个取出来，依次追加到当前列表的末尾
            [
                f"- 请求异常：`{evidence['request_error']}`",
                "",
            ]
        )

    lines.extend(
        [
            "",
            "## 2. Metrics 证据",
            "",
            "Metrics 负责回答：什么时候出问题，什么指标异常。第 39-41 天已经完成 PromQL、Grafana 和告警规则，本报告把它们作为排障入口。",
            "",
            "P95 延迟查询：",
            "",
            "```promql",
            "histogram_quantile(",
            "  0.95,",
            "  sum by (le) (",
            '    rate(aiops_http_request_duration_seconds_bucket{service="service_a", endpoint="/api/order"}[1m])',
            "  )",
            ")",
            "```",
            "",
            "5xx 错误率查询：",
            "",
            "```promql",
            'sum(rate(aiops_http_requests_total{service="service_a", http_status=~"5.."}[1m]))',
            "/",
            'sum(rate(aiops_http_requests_total{service="service_a"}[1m]))',
            "```",
            "",
            "排障含义：如果 Service A 的 P95 延迟或 5xx 错误率升高，说明用户入口已经受影响，但 Metrics 还不能单独证明根因在哪个服务。",
            "",
            "## 3. Trace 证据",
            "",
            "Trace 负责回答：问题发生在哪个调用环节。",
            "",
            f"- 命中的 trace_id：`{trace_id}`",
            f"- 涉及服务：`{', '.join(services) if services else '-'}`",
            f"- 日志事件数：`{len(trace_logs)}`",
            f"- 错误日志数：`{len(error_logs)}`",
            f"- 关键事件：`{', '.join(events) if events else '-'}`",
            "",
            "本地调用链：",
            "",
            "```text",
            "[Client]",
            "   |",
            "   v",
            "[Service A: GET /api/order]",
            "   |",
            "   v",
            "[Service B: GET /api/inventory]",
            "```",
            "",
            "## 4. Logs 证据",
            "",
            "Logs 负责回答：具体为什么失败或变慢。这里按 trace_id 精确查询，避免被其他并发请求的日志干扰。",
            "",
            build_log_table(trace_logs),
            "",
            "错误日志原始片段：",
            "",
            "```json",
            compact_json(error_logs[:5]),
            "```",
            "",
            "## 5. RCA 结论",
            "",
            root_cause,
            "",
            "## 6. 处置建议",
            "",
            "- 如果是 `slow` 模式：优先检查 Service B 的库存查询、数据库慢查询和连接池等待。",
            "- 如果是 `error` 模式：优先检查 Service B 的库存数据库连接、超时配置和异常处理。",
            "- Service A 不应盲目重启。A 的失败往往是下游 B 造成的级联影响。",
            "- 对 Agentic AIOps 来说，下一步可以把 trace_id 作为主键继续调用日志查询工具和 Top N 聚合工具。",
            "",
            "## 7. 为什么三类证据能降低误判",
            "",
            "Metrics 把问题限定在告警时间窗口，Trace 把问题限定在调用链节点，Logs 给出具体错误语义。三者联合后，Agent 的假设空间会从“所有服务都可能有问题”收缩到“某个 trace_id 下的某个下游 Span 和日志事件”，从而降低误报和幻觉式 RCA。",
            "",
            "## 8. 原始响应",
            "",
            "```json",
            compact_json(evidence["response_body"]),
            "```",
            "",
        ]
    )

    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect one Day47 request, query correlated logs, and write a Day48 RCA report.",
    )
    parser.add_argument(
        "--mode",
        choices=["normal", "slow", "error"],
        default="slow",
        help="normal=正常请求，slow=让 Service B 变慢，error=让 Service B 返回 500。",
    )
    parser.add_argument(
        "--service-a-url",
        default=DEFAULT_SERVICE_A_URL,
        help="Service A 的 /api/order 地址。",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help="Day47 JSONL 日志目录。",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).parent / "day48_rca_report.md",
        help="输出 Markdown 报告路径。",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    evidence = call_service(args.service_a_url, args.mode)
    trace_logs = query_trace_logs(evidence.get("trace_id"), args.log_dir)
    report = build_report(evidence, trace_logs)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")

    print(f"mode: {evidence['mode']}")
    print(f"http_status: {evidence['http_status']}")
    print(f"client_duration_ms: {evidence['client_duration_ms']}")
    print(f"trace_id: {evidence.get('trace_id')}")
    print(f"matched_logs: {len(trace_logs)}")
    print(f"report: {args.output}")


if __name__ == "__main__":
    main()
