# Contributing to nodus-observability

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-observability.git
cd nodus-observability
pip install -e ".[dev]"
```

The `dev` extra includes `python-json-logger` so JSON logging tests pass.

## Running tests

```bash
pytest tests/ -q
```

## Code style

- Python 3.11+
- Optional deps are imported under `try/except ImportError`. Context, logging
  and otel degrade gracefully when theirs is absent; `create_registry()`
  raises `ImportError` without `prometheus-client`, deliberately (a caller
  that asked for metrics must not silently get none)
- `create_registry()` must never use the global Prometheus registry
- ContextVars must be async-safe and reset-safe (always return a token for reset)

## Changing the API or behaviour

nodus-sdk and nodus-observability-framework call `configure_logging`,
`init_otel` and `create_registry`. The framework swallows errors from them, so
breaking one of them can pass its tests while switching a feature off. Read
[Compatibility](README.md#compatibility) in the README before changing those
names or keywords, a fallback for a missing extra, or a JSON log field. In the PR,
say what existing callers will see.

## Submitting changes

`main` is protected. Every change goes through a pull request, including the
maintainer's.

1. Fork the repo, or create a branch from `main`.
2. Add tests for any new behaviour.
3. Add an entry under `## [Unreleased]` in `CHANGELOG.md`, in the same PR.
4. Open a pull request saying what changes and why.
5. CI (`.github/workflows/ci.yml`) runs two jobs:
   - **`test`**:
     - pytest on Python 3.11, 3.12 and 3.13 without the optional extras, then on
       3.11 with `[all]`;
     - builds the wheel and sdist and checks them with `twine check`;
     - installs the wheel twice, bare and with `[all]`, and runs
       `.github/wheel_smoke.py` against each.
   - **`dependents`**: nodus-sdk's observability tests and
     nodus-observability-framework's suite against your branch.

   The PR can merge only when `test` passes and the branch is up to date with
   `main`. Use "Update branch" on the PR if it falls behind. `dependents` isn't
   required, but a failure there means a dependent would break.
