"""#3: init_otel leaves OTLP transport security to the exporter's standard
configuration, instead of always passing insecure=True."""
import sys
import types

import pytest

pytest.importorskip("opentelemetry.sdk.trace")

from nodus_observability import otel  # noqa: E402

EXPORTER_MODULE = "opentelemetry.exporter.otlp.proto.grpc.trace_exporter"


@pytest.fixture
def captured(monkeypatch):
    """Replace the gRPC exporter with one that records its arguments (so the
    test needs no grpcio and opens no connection), and reset init_otel's
    run-once flag."""
    calls = []

    class OTLPSpanExporter:
        def __init__(self, **kwargs):
            calls.append(kwargs)

        def export(self, spans):
            return None

        def shutdown(self):
            return None

        def force_flush(self, timeout_millis=None):
            return True

    module = types.ModuleType(EXPORTER_MODULE)
    module.OTLPSpanExporter = OTLPSpanExporter
    monkeypatch.setitem(sys.modules, EXPORTER_MODULE, module)
    monkeypatch.setattr(otel, "_initialized", False)
    monkeypatch.setattr(otel.trace, "set_tracer_provider", lambda provider: None)
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "collector.example.com:4317")
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_INSECURE", raising=False)
    return calls


def test_only_the_endpoint_is_passed_by_default(captured):
    otel.init_otel("svc")
    # Through 0.1.0: [{'endpoint': ..., 'insecure': True}], which forced
    # plaintext for a scheme-less endpoint and ignored the env variables.
    assert captured == [{"endpoint": "collector.example.com:4317"}]


def test_the_env_setting_is_left_to_the_exporter(captured, monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_INSECURE", "false")
    otel.init_otel("svc")
    assert "insecure" not in captured[0]


@pytest.mark.parametrize("value", [True, False])
def test_an_explicit_insecure_is_passed_through(captured, value):
    otel.init_otel("svc", insecure=value)
    assert captured == [{"endpoint": "collector.example.com:4317", "insecure": value}]


def test_service_name_is_still_the_first_positional_parameter(captured):
    otel.init_otel("svc")       # how nodus-sdk calls it
    assert len(captured) == 1
