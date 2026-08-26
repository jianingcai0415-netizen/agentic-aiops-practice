from opentelemetry import trace
from opentelemetry.propagate import set_global_textmap
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


# sdk：具体实现”（Software Development Kit），是真正的执行引擎，Resource 是一个不可变的容器，专门用来存放服务的标签（键值对）
# TracerProvider：这是一个类（我们把它实例化成一个对象），它是整个追踪系统的中央工厂
# 构造参数：它接收一个 resource 参数，作用：它负责分配 trace_id 和 span_id，并且管理所有正在进行的请求追踪
# ConsoleSpanExporter 把追踪数据打印到终端（print）；SimpleSpanProcessor 负责在 Span 结束时，立刻把它交给导出器
# propagation.tracecontext：这是一个遵循 W3C 国际标准 的传播器模块
def setup_tracing(service_name: str):
    resource = Resource.create(
        {
            "service.name": service_name,
            "deployment.environment": "local",
        }
    )
    # Resource.create({...})：创建一个不可变的“资源对象”，用来标记这条追踪数据是从哪个服务、哪个环境发出来的

    provider = TracerProvider(resource=resource)
    # TracerProvider：这是整个追踪系统的“大脑”。它负责在内存中存储和管理所有的追踪上下文；参数：关键字参数 resource=
    # 以前用 uuid4() 随机生成 ID，是“无政府状态”。现在有了 TracerProvider，所有 ID 都由这个“政府”统一发放和管理
    processor = SimpleSpanProcessor(ConsoleSpanExporter())
    # ConsoleSpanExporter()：一个“打印机”。当一个请求结束（Span 结束）时，它会把该请求的完整追踪信息（trace_id、span_id、耗时等）以 JSON 格式打印到你的终端屏幕上。
    # SimpleSpanProcessor：一个“搬运工”。它监听 Span 结束事件，然后立刻调用上面的“打印机”
    provider.add_span_processor(processor)
    # 告诉中央工厂(provider)：以后你生产出 trace_id 和 span_id，请顺便通知这个搬运工带走。

    trace.set_tracer_provider(provider)
    # 把这个 provider 注册为全局单例。从此以后，你在任何文件里写 trace.get_current_span()，代码都会自动找到这个 provider 去拿数据

    # 明确使用 W3C Trace Context，把 trace_id/span_id 放进 traceparent header。
    # TraceContextTextMapPropagator()：遵循 W3C Trace Context 标准。
    # 这个标准规定，trace_id 必须放在 HTTP 头 traceparent 里传递（格式如 00-<trace_id>-<span_id>-01）
    # set_global_textmap：设置全局的文本映射传播器，把这个“标准信使”设为全局默认
    set_global_textmap(TraceContextTextMapPropagator())

    return trace.get_tracer(service_name)


def trace_ids() -> dict:
    span = trace.get_current_span()
    # span 变量指向一个“Span 对象”（代表当前请求的一个操作片段，比如“处理 /api/order”）
    context = span.get_span_context()
    # context 变量指向一个 SpanContext 对象。这个对象里包含三个核心东西：trace_id（整数）、span_id（整数）、is_valid（布尔值）

    if not context.is_valid:
        return {
            "trace_id": None,
            "span_id": None,
        }

    return {
        "trace_id": format(context.trace_id, "032x"),
        "span_id": format(context.span_id, "016x"),
    }
