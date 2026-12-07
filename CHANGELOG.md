# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.2.0] — 2026-12-06

**A scheme-less OTLP endpoint now uses TLS** (#3). A plaintext collector configured
as `collector:4317` needs `http://collector:4317` or
`OTEL_EXPORTER_OTLP_INSECURE=true`; otherwise the TLS handshake fails and spans are
not exported. Under the README's Compatibility rules, this makes the next release a
minor (0.2.0).

### Fixed

- **#3: `init_otel` always passed `insecure=True` to the OTLP exporter.** That
  overrode the exporter's own choice. A scheme-less endpoint, the usual gRPC form, was
  sent in plaintext, and `OTEL_EXPORTER_OTLP_INSECURE=false` and the certificate
  variables were ignored, although spans can carry request attributes. Now only the
  endpoint is passed, and the exporter's standard configuration decides.

### Added

- **`py.typed`.** The package already had type hints, but without this marker mypy
  and other type checkers ignored them in an installed copy.
- **PyPI metadata.** Adds Python 3.13 (CI runs 3.11–3.13), `Typing :: Typed` and topic
  classifiers, and Changelog and Issues links. `license` is now the SPDX expression
  `"MIT"` rather than the deprecated `{ text = ... }` table.
- **`init_otel(service_name, *, insecure=None)`.** `insecure=True` or `False` overrides
  the exporter's transport settings (#3). `service_name` stays the first positional
  parameter.
- **README: "Compatibility".** Lists what nodus-sdk and nodus-observability-framework
  rely on (the three root names and their keywords, the fallbacks without an extra,
  the JSON log fields) and which changes break them.

---

## [0.1.0] — 2026-05-31

Initial release.

### Added

- **Trace ContextVars (zero dependencies)** — async-safe context propagation:
  `get_trace_id` / `set_trace_id` / `reset_trace_id` / `ensure_trace_id`
  (auto-generates UUID v4 if unset).
  `get_parent_event_id` / `set_parent_event_id` / `reset_parent_event_id`.
  `is_pipeline_active` / `set_pipeline_active` / `reset_pipeline_active`.
  `get_current_request` / `set_current_request` / `reset_current_request`.
  `get_current_execution_context` / `set_current_execution_context` /
  `reset_current_execution_context`.

- **`configure_logging(*, env, log_level, json_logs, force, get_trace_id_fn,
  get_request_fn, get_context_fn)`** — sets up the root logger with JSON
  formatting (via `pythonjsonlogger`) when `json_logs=True`; `json_logs=None`
  picks JSON from `LOG_FORMAT` or for production/staging `env`.
  Falls back to plain text when `python-json-logger` is not installed.
  Correlation fields (`trace_id`, `user_id`, `env`) come from the
  `get_*_fn` callables passed in. Requires `[logging]` extra for JSON output.

- **`init_otel(service_name)`** — bootstraps `TracerProvider` with OTLP gRPC
  exporter. Reads `OTEL_EXPORTER_OTLP_ENDPOINT` from environment. No-op when
  `[otel]` extra not installed. Requires `[otel]` extra.

- **`get_tracer(name)`** — returns a tracer (noop `_NoopTracer` when OTel
  not installed).

- **`span_context_from_trace_id(hex_trace_id)`** — converts a hex trace ID
  to an OTel `SpanContext` for distributed trace propagation.

- **`create_registry()`** — creates a fresh `CollectorRegistry` (never uses
  the global default — avoids metric pollution between tests/instances).
  `Counter`, `Gauge`, `Histogram` re-exported from `prometheus_client`.
  Requires `[metrics]` extra.

- **27 tests** across three test files (context, logging, otel).

- **No required dependencies** — all extras optional. Core ContextVars are
  pure stdlib. JSON logging requires `[logging]`, OTel requires `[otel]`,
  Prometheus requires `[metrics]`.

No git tags or GitHub releases exist for this package; each version links to
its PyPI release.

[0.2.0]: https://github.com/Masterplanner25/nodus-observability/releases/tag/v0.2.0
[0.1.0]: https://pypi.org/project/nodus-observability/0.1.0/
