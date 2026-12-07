"""Smoke-test the installed wheel. Run by CI from /tmp, so the checkout can't
shadow it, twice: once with no extras (`bare`) and once with `[all]` (`all`).

Both: py.typed and LICENSE ship, nothing is required at runtime, and the three
names nodus-sdk and nodus-observability-framework call keep their signatures.
bare: the documented fallbacks (create_registry raises ImportError, tracing
is a no-op). all: a JSON log line carries the trace ID, a counter in a
dedicated registry is exported, and init_otel without an endpoint stays a no-op.
"""
import importlib.metadata
import importlib.resources
import inspect
import io
import json
import logging
import sys

mode = sys.argv[1]
assert mode in ("bare", "all"), mode

import nodus_observability as obs  # noqa: E402

assert "/tmp/wheel-" in obs.__file__, obs.__file__
assert importlib.resources.files("nodus_observability").joinpath("py.typed").is_file(), "py.typed missing"
assert any(f.name == "LICENSE" for f in importlib.metadata.files("nodus-observability")), "LICENSE missing"
requires = [r for r in (importlib.metadata.requires("nodus-observability") or []) if "extra ==" not in r]
assert requires == [], f"runtime dependencies declared: {requires}"

# The contract with nodus-sdk and nodus-observability-framework.
params = inspect.signature(obs.configure_logging).parameters
for name in ("env", "log_level", "get_trace_id_fn"):
    assert params[name].kind is inspect.Parameter.KEYWORD_ONLY, name
first = next(iter(inspect.signature(obs.init_otel).parameters.values()))
assert first.name == "service_name" and first.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
assert callable(obs.create_registry)

trace_id = obs.ensure_trace_id()
assert obs.get_trace_id() == trace_id

obs.init_otel("smoke")            # no OTEL_EXPORTER_OTLP_ENDPOINT: a no-op either way
with obs.get_tracer("smoke").start_as_current_span("s"):
    pass

if mode == "bare":
    try:
        obs.create_registry()
    except ImportError:
        pass
    else:
        raise AssertionError("create_registry() must raise ImportError without prometheus-client")
    assert isinstance(obs.get_tracer("smoke"), obs._NoopTracer)
else:
    from prometheus_client import generate_latest

    registry = obs.create_registry()
    counter = obs.Counter("smoke_total", "Smoke", registry=registry)
    counter.inc(3)
    assert b"smoke_total 3.0" in generate_latest(registry)

    stream = io.StringIO()
    sys.stderr, saved = stream, sys.stderr          # the handler binds sys.stderr when built
    try:
        obs.configure_logging(env="production", force=True, get_trace_id_fn=obs.get_trace_id)
        logging.getLogger("smoke").warning("hello")
    finally:
        sys.stderr = saved
    record = json.loads(stream.getvalue().strip().splitlines()[-1])
    assert record["message"] == "hello" and record["trace_id"] == trace_id, record

print("ok", mode, obs.__file__)
