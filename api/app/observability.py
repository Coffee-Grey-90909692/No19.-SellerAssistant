"""
@Author: Grey
@Time: 2026/12/29
@Desc: Configure OpenTelemetry tracing for the application.
       配置应用的 OpenTelemetry 链路追踪。
"""

from threading import Lock

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import get_settings


# 防止多个线程同时初始化追踪系统。
_configure_lock = Lock()

# 记录追踪系统是否已经完成初始化。
_configured = False


def configure_observability() -> None:
    """Initialize tracing when an OTLP endpoint is configured.
    配置了 OTLP 地址时初始化链路追踪。
    """
    global _configured

    settings = get_settings()

    # 未配置导出地址时，不启动 OTLP 导出。
    if _configured or not settings.otel_exporter_otlp_endpoint:
        return

    with _configure_lock:
        # 双重检查，避免多个线程重复初始化。
        if _configured:
            return

        # 定义当前服务的元数据。
        resource = Resource.create(
            {
                "service.name": settings.otel_service_name,
                "deployment.environment.name": settings.app_env,
            }
        )

        # 创建追踪 Provider。
        provider = TracerProvider(resource=resource)

        # 创建 OTLP HTTP 导出器。
        exporter = OTLPSpanExporter(
            endpoint=settings.otel_exporter_otlp_endpoint,
        )

        # 使用批处理方式导出 Span。
        provider.add_span_processor(BatchSpanProcessor(exporter))

        # 将 Provider 设置为全局追踪 Provider。
        trace.set_tracer_provider(provider)

        _configured = True