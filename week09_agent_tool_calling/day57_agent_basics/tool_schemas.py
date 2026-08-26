import json
from typing import Any

AIOPS_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "query_metrics",
            "description": (
                "查询指定服务在某个时间窗口内的核心指标。"
                "当 Agent 需要判断 QPS、错误率、P95 延迟、CPU、内存是否异常时调用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "服务名，如 service_a",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "开始时间，ISO 8601 格式",
                    },
                    "end_time": {
                        "type": "string",
                        "description": "结束时间，ISO 8601 格式",
                    },
                    "metrics": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要查询的指标名，如 qps、error_rate、p95_latency_seconds",
                    },
                },
                "required": ["service", "start_time", "end_time", "metrics"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_error_logs",
            "description": (
                "查询指定服务在某个时间窗口内的 ERROR 日志。"
                "当 Agent 需要定位具体异常堆栈、错误类型、trace_id 时调用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "服务名，如 service_b",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "开始时间，ISO 8601 格式",
                    },
                    "end_time": {
                        "type": "string",
                        "description": "结束时间，ISO 8601 格式",
                    },
                    "level": {
                        "type": "string",
                        "enum": ["ERROR", "WARNING", "INFO"],
                        "description": "日志级别，排障时通常优先查 ERROR",
                    },
                    "keyword": {
                        "type": "string",
                        "description": "可选关键字，如 timeout、database、connection refused",
                    },
                    "top_n": {"type": "integer", "description": "返回最高频错误数量"},
                },
                "required": ["service", "start_time", "end_time", "level"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_deployments",
            "description": (
                "查询指定服务在告警前后的发布记录。"
                "当 Agent 需要判断故障是否由近期发布、配置变更、镜像升级引发时调用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "服务名，如 service_a",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "开始时间，ISO 8601 格式",
                    },
                    "end_time": {
                        "type": "string",
                        "description": "结束时间，ISO 8601 格式",
                    },
                },
                "required": ["service", "start_time", "end_time"],
                "additionalProperties": False,
            },
        },
    },
]


def list_tool_names() -> list[str]:
    return [tool["function"]["name"] for tool in AIOPS_TOOL_SCHEMAS]


def get_tool_schema(name: str) -> dict[str, Any]:
    for tool in AIOPS_TOOL_SCHEMAS:
        if tool["function"]["name"] == name:
            return tool
    raise ValueError(f"Unknown tool: {name}")


def main() -> None:
    print("Available AIOps tools:")
    for name in list_tool_names():
        print(f"- {name}")

    print("\nFull tool schemas:")
    print(json.dumps(AIOPS_TOOL_SCHEMAS, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
