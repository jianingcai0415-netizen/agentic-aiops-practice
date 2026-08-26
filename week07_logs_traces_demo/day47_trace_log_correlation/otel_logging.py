import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)  # mkdir()：Make Directory


def setup_tracing(service_name: str):
    resource = Resource.create(
        {
            "service.name": service_name,
            "deployment.environment": "local",
        }
    )

    provider = TracerProvider(resource=resource)
    processor = SimpleSpanProcessor(ConsoleSpanExporter())
    provider.add_span_processor(processor)

    trace.set_tracer_provider(provider)

    return trace.get_tracer(service_name)


def configure_json_logger(service_name: str) -> logging.Logger:
    logger = logging.getLogger(service_name)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    # 如果设为 True：当你调用 logger.info(...) 时，消息不仅会交给这个 logger 自己的处理器，还会向上传递给它的父级 Logger
    # （最终传到根 Logger root）。如果根 Logger 也有处理器（比如控制台输出），你的 JSON 消息会被打印两次。
    # 设为 False：切断这条向上传播的通道。消息只交给这个 logger 自己绑定的处理器（file_handler 和 console_handler），
    # 绝对不会重复输出。这是在微服务日志配置中的标准做法

    if logger.handlers:
        return logger

    formatter = logging.Formatter("%(message)s")

    file_handler = logging.FileHandler(  # logging.FileHandler(...)：实例化一个文件处理器。它的职责是把日志消息写入硬盘文件
        LOG_DIR / f"{service_name}.jsonl",
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    # 将第 8 行创建的格式器绑定给这个文件处理器。之后文件写入时，只保留 %(message)s 的内容

    console_handler = (
        logging.StreamHandler()
    )  # 实例化一个流处理器。默认情况下，它会将消息输出到 sys.stderr（标准错误流）。
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def span_context_fields(span=None) -> dict[str, str | None]:
    if span is None:
        span = trace.get_current_span()

    context = span.get_span_context()

    if not context.is_valid:
        return {
            "trace_id": None,
            "span_id": None,
        }

    return {
        "trace_id": format(context.trace_id, "032x"),
        "span_id": format(context.span_id, "016x"),
    }


def write_json_log(
    logger: logging.Logger,
    service_name: str,
    level: str,
    event: str,
    message: str,
    span=None,
    **extra: Any,
) -> None:
    record = {
        "timestamp": now_iso(),
        "level": level,
        "service": service_name,
        "event": event,
        "message": message,
    }

    record.update(span_context_fields(span))
    record.update(extra)

    logger.log(
        getattr(logging, level),
        json.dumps(record, ensure_ascii=False),
    )
