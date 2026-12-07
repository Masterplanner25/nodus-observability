"""OpenTelemetry bootstrap with noop fallback."""
from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
_initialized = False

try:
    from opentelemetry import trace
    from opentelemetry.sdk.resources import Resource, SERVICE_NAME
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    _OTEL_AVAILABLE = True
except ImportError:
    trace = None
    Resource = None
    SERVICE_NAME = None
    TracerProvider = None
    BatchSpanProcessor = None
    _OTEL_AVAILABLE = False


class _NoopSpan:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def set_status(self, *args, **kwargs):
        return None

    def record_exception(self, *args, **kwargs):
        return None


class _NoopTracer:
    def start_as_current_span(self, *args, **kwargs):
        return _NoopSpan()


def init_otel(service_name: str = "app", *, insecure: bool | None = None) -> None:
    """Initialize OTEL TracerProvider. Safe to call multiple times (idempotent).

    Reads ``OTEL_EXPORTER_OTLP_ENDPOINT`` from the environment.  When the
    variable is not set, tracing is a no-op.  When the opentelemetry packages
    are not installed, tracing is silently disabled.

    Transport security is the OTLP exporter's standard configuration: an
    ``https://`` endpoint uses TLS, ``http://`` doesn't, and a scheme-less
    endpoint (``collector:4317``) uses TLS unless
    ``OTEL_EXPORTER_OTLP_INSECURE=true``. ``OTEL_EXPORTER_OTLP_CERTIFICATE``
    and the client-certificate variables apply. *insecure* overrides all of
    that when given. Through 0.1.0 ``insecure=True`` was always passed, so a
    scheme-less endpoint was plaintext and those variables were ignored (#3).
    """
    global _initialized
    if _initialized:
        return
    if not _OTEL_AVAILABLE:
        logger.info("[otel] OpenTelemetry packages not installed — tracing is no-op")
        _initialized = True
        return

    resource = Resource.create({SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)

    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if otlp_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter,
            )

            kwargs = {"endpoint": otlp_endpoint}
            if insecure is not None:
                kwargs["insecure"] = insecure
            exporter = OTLPSpanExporter(**kwargs)
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info("[otel] OTLP exporter configured: %s", otlp_endpoint)
        except Exception as exc:
            logger.warning("[otel] OTLP exporter setup failed (tracing disabled): %s", exc)
    else:
        logger.info("[otel] OTEL_EXPORTER_OTLP_ENDPOINT not set — tracing is no-op")

    trace.set_tracer_provider(provider)
    _initialized = True


def get_tracer(name: str = "app"):
    """Return a tracer. Returns a no-op tracer when OTEL is unavailable."""
    if not _OTEL_AVAILABLE:
        return _NoopTracer()
    return trace.get_tracer(name)


def span_context_from_trace_id(trace_id_hex: str | None):
    """Convert a hex trace ID string to an OTEL SpanContext for linking.

    Returns None when OTEL is unavailable or the ID is not parseable.
    """
    if not _OTEL_AVAILABLE or not trace_id_hex:
        return None
    try:
        tid = int(trace_id_hex.replace("-", "")[:32], 16)
        sid = tid & ((1 << 64) - 1)
        if sid == 0:
            sid = 1
        return trace.SpanContext(
            trace_id=tid,
            span_id=sid,
            is_remote=True,
            trace_flags=trace.TraceFlags(trace.TraceFlags.SAMPLED),
            trace_state=trace.TraceState(),
        )
    except Exception:
        return None
