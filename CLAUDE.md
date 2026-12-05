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
`metrics.py`** (`create_registry`, the `Counter`/`Gauge`/`Histogram` re-exports), so a
change there is unchecked by this suite.

**There is no CI in this repo.** A local run is the only check. `ruff check .` is not
clean today and there is no ruff config here, so it is not a gate.

## Gotchas

- **Missing extras behave differently per function.** `init_otel()` is a logged no-op when
  OpenTelemetry is not installed or `OTEL_EXPORTER_OTLP_ENDPOINT` is unset;
  `create_registry()` raises `ImportError` without `prometheus-client`. nodus-sdk checks
  for both packages itself before calling, so that a flag it cannot honour raises rather
  than doing nothing (nodus-sdk#10, where a swallowed `create_registry()` error left
  `prometheus=True` with no registry). Keep `create_registry()` raising.
- `_NoopSpan` and `_NoopTracer` are in `__all__` despite the underscore.
- The 0.1.0 CHANGELOG entry gives `configure_logging(env, service, level, json_logs)`;
  the real signature in `nodus_observability/logging.py` is keyword-only `env`,
  `log_level`, `json_logs`, `force`, `get_trace_id_fn`. Trust the code.

## Version: one place

`pyproject.toml` (`version =`). No `__version__`, no test pins it. The status lines in
`README.md` and `llms.txt` name it as prose (`llms.txt` still says "not yet published";
it is on PyPI).

## Release

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] — date`; bump `pyproject.toml` and the status
   lines.
2. Run the suite, and the framework's suite (`C:\dev\nodus-observability-framework`) since
   it depends on this package. PR to `main` and merge it (`main` requires a PR).
3. Clear `dist/` (it holds older builds), then from a clean tree `python -m build` →
   `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_observability-X.Y.Z*` (account-scoped token in
   `~/.pypirc`). **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds (none
   exist yet; 0.1.0 was PyPI-only).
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
