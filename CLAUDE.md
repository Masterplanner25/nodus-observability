# nodus-observability — Claude instructions

## What this is, and where it sits

Observability primitives: trace and request `ContextVar`s (`get_trace_id`,
`ensure_trace_id`, `set_current_request`, ...), `configure_logging()` (structured JSON
logging when `python-json-logger` is present), `init_otel()`/`get_tracer()` for
OpenTelemetry, and `create_registry()` for a dedicated Prometheus registry. No required
dependencies; `[logging]`, `[otel]` and `[metrics]` extras. Published to **PyPI** as
`nodus-observability` (module `nodus_observability`).

- It does **not** depend on `nodus-lang` and is **not** a registered dependent (not in
  `tools/nodus_lang_dependents.json` in the language repo, `C:\dev\Coding Language`).
- **Two companions depend on it, and both call the same three names**:
  - **nodus-sdk** (`[observability]`, `[metrics]`, `[otel]` extras):
    `C:\dev\nodus-sdk\nodus_sdk\bridges\observability.py` loads
    `_require("nodus_observability", "configure_logging")`, `"init_otel"` and
    `"create_registry"`, and calls `configure_logging()`, `init_otel(service_name)`
    (positional) and `create_registry()`.
  - **nodus-observability-framework** (`C:\dev\nodus-observability-framework`) declares
    `nodus-observability>=0.1.0` and imports `init_otel`, `configure_logging` and
    `create_registry` from the package root, calling `configure_logging(env=,
    log_level=, get_trace_id_fn=)`.

  So **`configure_logging`, `init_otel` and `create_registry` must stay exported from the
  package root, with those keyword names, and `init_otel` must keep `service_name` as its
  first positional parameter.** Renaming or removing one breaks nodus-sdk loudly (it
  raises a version mismatch) and **breaks the framework silently**: its
  `init_observability()` wraps each call in `except Exception` and logs at debug level,
  so a missing name just switches that feature off.

## Running and testing

```powershell
cd C:\dev\nodus-observability
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

Test files cover `context`, `logging` and `otel`. **There is no test for
`metrics.py`** in `tests/`; CI's wheel smoke test is the only check of
`create_registry` (it raises without `[metrics]`, and a counter is exported with it).

The language repo's `.venv` has **neither OpenTelemetry nor `python-json-logger`**, so a
local run there only exercises the fallback paths. A venv with `.[all,dev]` exercises the
real ones (27 passed both ways on 2026-12-06).

`ruff check .` is not clean today and there is no ruff config here, so it is not a gate.

**CI** (`.github/workflows/ci.yml`, since 2026-12-06) has two jobs:
- **`test`**, the required status check on `main` (branches up to date, applied to
  admins). It runs pytest with `[dev]` only on Python 3.11, 3.12 and 3.13, the versions
  the classifiers list, then with `[all,dev]` on 3.11, where any skip fails the step
  (`tests/test_otel_transport.py` skips without OpenTelemetry, so it runs only there). It builds the wheel and sdist and
  runs `twine check`. It then installs the wheel twice and runs
  `.github/wheel_smoke.py`:
  - **bare**: `create_registry()` raises `ImportError` and the tracer is a no-op;
  - **with `[all]`**: a JSON log line carries the trace ID, and a counter in a
    dedicated registry is exported.

  Both check that nothing is required at runtime, that `py.typed` and `LICENSE` ship,
  and the signatures of the three names below. If the job is renamed, the protection
  rule has to change with it.
- **`dependents`**, not required. It runs nodus-sdk's
  `test_bridges_observability.py` and `test_optional_bridges_attach_something.py`; a
  skip naming observability fails the step. It also runs nodus-observability-framework's
  whole suite with `[all,dev]`. Each runs in its own venv with this checkout installed
  over the PyPI release. Locally: 14 passed and 18 skipped (other packages) for
  nodus-sdk, 57 passed for the framework.

## Gotchas

- **Missing extras behave differently per function.** `init_otel()` is a logged no-op when
  OpenTelemetry is not installed or `OTEL_EXPORTER_OTLP_ENDPOINT` is unset;
  `create_registry()` raises `ImportError` without `prometheus-client`. nodus-sdk checks
  for both packages itself before calling, so that a flag it cannot honour raises rather
  than doing nothing (nodus-sdk#10, where a swallowed `create_registry()` error left
  `prometheus=True` with no registry). Keep `create_registry()` raising.
- `_NoopSpan` and `_NoopTracer` are in `__all__` despite the underscore.
- `configure_logging` is keyword-only (`env`, `log_level`, `json_logs`, `force`,
  `get_trace_id_fn`, `get_request_fn`, `get_context_fn`) and reads no ContextVar itself:
  `trace_id` is empty unless `get_trace_id_fn` is passed. Trust the code.

## Version: one place

`pyproject.toml` (`version =`). No `__version__`, no test pins it. The status lines in
`README.md` and `llms.txt` name it as prose.

## Release

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] — date`; bump `pyproject.toml` and the status
   lines.
2. Run the suite, and the framework's suite (`C:\dev\nodus-observability-framework`) since
   it depends on this package. PR to `main` and merge it (`main` requires a PR).
3. Clear `dist/` (it holds older builds), then from a clean tree `python -m build` →
   `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_observability-X.Y.Z*` (account-scoped token in
   `~/.pypirc`). **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
   0.1.0 was PyPI-only (no tag or release); 0.2.0 (2026-12-06) is the first tagged one.
6. `pip install nodus-observability==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API
   and simple index lag for minutes after an upload; that is not a failed upload.
7. If one of the three names above changed, run `C:\dev\nodus-sdk`'s suite against it.

## Repo mechanics

- Default branch `main`. Branch, PR, the user merges. Commit with the
  `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>` trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
