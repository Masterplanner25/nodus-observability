# nodus-observability

OpenTelemetry bootstrap, Prometheus registry, structured JSON logging, and async-safe trace ContextVars. No required dependencies: JSON logging, OTel and Prometheus are optional extras, and each part degrades when its extra is missing.

> **Status:** v0.1.0 — published on [PyPI](https://pypi.org/project/nodus-observability/).

## Install

```bash
pip install nodus-observability                    # core only (stdlib)
pip install "nodus-observability[logging]"         # + python-json-logger
pip install "nodus-observability[metrics]"         # + prometheus-client
pip install "nodus-observability[otel]"            # + opentelemetry stack
pip install "nodus-observability[all]"             # everything
```

| Without the extra | Behaviour |
|---|---|
| `[logging]` | `configure_logging(json_logs=True)` falls back to the plain-text format |
| `[otel]` | `init_otel()` logs and does nothing; `get_tracer()` returns a no-op tracer |
| `[metrics]` | `create_registry()` raises `ImportError`; `Counter`, `Gauge`, `Histogram` are `None` |

## Trace context

```python
from nodus_observability import set_trace_id, get_trace_id, reset_trace_id, ensure_trace_id

tok = set_trace_id("req-abc-123")
print(get_trace_id())
reset_trace_id(tok)
print(get_trace_id())
```

Output:

```
req-abc-123
None
```

`get_trace_id(default=None)` returns `default` when no trace ID is set.
`ensure_trace_id()` returns the current trace ID, or sets a new UUID4 (or the
ID you pass) and returns it; it gives you no token to reset. The same
get/set/reset trio exists for `parent_event_id`, `pipeline_active`,
`current_request` and `current_execution_context`, and
`get_current_trace_id` / `set_current_trace_id` / `reset_current_trace_id`
are aliases of the trace-ID functions.

## Structured logging

```python
import logging
from nodus_observability import configure_logging, get_trace_id, set_trace_id

configure_logging(
    env="development",
    log_level="INFO",
    json_logs=False,
    get_trace_id_fn=get_trace_id,   # inject trace_id from the ContextVar
)
set_trace_id("req-abc-123")
logging.getLogger("demo").info("hello")
```

Output (on stderr):

```
2026-12-05T17:00:15 INFO demo [trace_id=req-abc-123 user_id= env=development] hello
```

`configure_logging` takes keyword arguments only: `env`, `log_level`,
`json_logs`, `force`, `get_trace_id_fn`, `get_request_fn`, `get_context_fn`.

- **Correlation fields come only from the callables you pass.** Without
  `get_trace_id_fn`, `trace_id` is empty even when a trace ID is set.
  `user_id` is read from `get_request_fn().state.user_id`, then from
  `get_context_fn()` (a dict's `"user_id"` or an object's `user_id`).
- **`json_logs=None` (the default) picks the format**: the `LOG_FORMAT`
  environment variable (`json` or `text`) wins; otherwise JSON when `env` is
  `production`, `prod` or `staging`, and text otherwise. JSON needs the
  `[logging]` extra.
- It installs one handler on the root logger, replacing the others, unless
  its own handler is already the only one; then it updates that one in place.
  `force=True` always replaces.
- With `env` `production` or `prod`, it also sets the `uvicorn.access`,
  `sqlalchemy.engine` and `apscheduler` loggers to `WARNING`.

## OTel tracing

```python
from nodus_observability import init_otel, get_tracer

init_otel(service_name="my-service")   # reads OTEL_EXPORTER_OTLP_ENDPOINT
tracer = get_tracer("my-module")

with tracer.start_as_current_span("my-operation") as span:
    result = sum(range(10))   # your work here
```

`init_otel` runs once per process; later calls do nothing. With the `[otel]`
extra it installs a `TracerProvider`. Spans are exported only when
`OTEL_EXPORTER_OTLP_ENDPOINT` is set, over OTLP gRPC with `insecure=True`;
when the variable is unset, or the exporter cannot be set up, the provider
has no exporter and a log line says so.

Without OpenTelemetry installed, `get_tracer` returns a no-op tracer. Its only
method is `start_as_current_span`, and its span has only `set_status()` and
`record_exception()`, so code that calls other span methods (such as
`set_attribute`) needs the `[otel]` extra. With OpenTelemetry, `set_status`
takes an OTel `Status` or `StatusCode`: a plain string such as `"ok"` leaves
the status `UNSET`.

`span_context_from_trace_id(hex_id)` turns a hex trace ID (dashes allowed) into
a remote, sampled `SpanContext` for linking. It returns `None` without
OpenTelemetry or for an unparseable ID.

## Prometheus metrics

```python
from nodus_observability import create_registry, Counter

REGISTRY = create_registry()   # never use the default global registry

requests_total = Counter(
    "myapp_requests_total",
    "Total requests",
    ["method", "status"],
    registry=REGISTRY,
)
requests_total.labels(method="GET", status="200").inc()
```

`Counter`, `Gauge` and `Histogram` are `prometheus_client`'s own classes,
re-exported.

## Extracted from

`AINDY/platform_layer/trace_context.py`, `otel.py`, `metrics.py`, and `log_config.py` in the A.I.N.D.Y. runtime.
