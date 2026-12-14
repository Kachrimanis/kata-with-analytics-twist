# Plan 11: Engineering hygiene

Small, visible improvements. A reviewer can see and run them.

## 1. Linting with ruff

- Add `ruff` to dev dependencies in `pyproject.toml`.
- Keep `[tool.ruff]` and `[tool.ruff.lint]` config. Remove `[tool.isort]`, `[tool.black]`, `[tool.pylint.format]`, `[tool.flake8]`, `[tool.autopep8]` sections: we only use ruff.
- Replace the TODO stub in `Makefile` lint target with `ruff check .`.
- Fix whatever ruff finds (expect unused imports, maybe a few style issues).

## 2. Pre-commit hook

- Add `.pre-commit-config.yaml` with one hook: `ruff check` (via `astral-sh/ruff-pre-commit`).
- Do not add ruff format: the codebase is not currently formatted with it, and auto-formatting the whole repo in a hygiene commit is noise.

## 3. make check-data

- New script `tools/check_data.py` that:
  1. Profiles a folder with `profile_data.run_checks`.
  2. Cleans it with `clean_data.clean` into a temp directory.
  3. Profiles the cleaned result again.
  4. Compares the second profile against an allowed-violations list. Only two rules are allowed to have violations after cleaning: the date gap and the "each item appears on every date" rule (both caused by the Sep 18 outage).
  5. For the date gap rule: always prints which dates are missing. Today that is Sep 18. If next month three days are missing, the check still passes (a gap is a gap) but the output names every missing date so a human sees it.
  6. If any other rule still has violations, exits non-zero and prints which rules failed.
- New Makefile target: `check-data: $(VENV)` runs `python tools/check_data.py data/`.
- Purpose: next month's export can be validated without repeating manual steps.

## 4. GitHub Actions CI

- `.github/workflows/ci.yml`, triggered on push.
- Checkout with `fetch-depth: 0` (full history) because `make data-legacy` builds the old engine from the first commit.
- Steps: checkout (full), install uv, `make data` + `make data-legacy` (tests read data_corrected/ and data_legacy_clean/), `make lint`, `make test`, `make check-data`.
- Skip eval: needs an API key and costs money.
- Python 3.13, ubuntu-latest.

## 5. Test coverage

- Add `pytest-cov` to dev dependencies.
- Change `Makefile` test target to run `pytest --cov --cov-report=term-missing:skip-covered`.
- One summary line in the output is enough. No coverage target or gate.

## 6. Type hints on public functions

Only on functions that other modules import. Not everywhere.

- `analytics/kpis.py`: add return types to all public functions (`list[dict]`, `int`, `str | None`, etc.) and type the `conn` parameter as `duckdb.DuckDBPyConnection`.
- `agent/tools.py`: add return types to `tool_*` functions, `call_tool`, `anthropic_tool_definitions`. Type `_validate_sql`.
- `tools/profile_data.py`: `run_checks` already has types. No change.
- `tools/clean_data.py`: `clean` already has types. No change.

No changes to internal helpers, test files, or app tabs.

## Commit plan

Four commits, stop after each for review:

1. **ruff + pre-commit:** pyproject.toml (add ruff, remove dead config), Makefile lint target, .pre-commit-config.yaml, fix ruff findings
2. **check-data:** tools/check_data.py, Makefile check-data target
3. **coverage + type hints:** pyproject.toml (add pytest-cov), Makefile test target, type hints in kpis.py and tools.py
4. **CI:** .github/workflows/ci.yml
