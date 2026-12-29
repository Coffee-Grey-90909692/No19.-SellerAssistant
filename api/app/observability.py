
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


_configure_lock = Lock()
_configured = False


def configure_observability() -> None:
    """Initialize tracing when an OTLP endpoint is configured.
    配置了 OTLP 地址时初始化链路追踪。
    """
    global _configured

    settings = get_settings()
    if _configured or not settings.otel_exporter_otlp_endpoint:
        return

    with _configure_lock:
        if _configured:
            return

        resource = Resource.create(
            {
                "service.name": settings.otel_service_name,
                "deployment.environment.name": settings.app_env,
            }
        )

        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(
            endpoint=settings.otel_exporter_otlp_endpoint,
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        _configured = True
