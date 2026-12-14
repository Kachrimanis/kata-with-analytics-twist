.EXPORT_ALL_VARIABLES:

# Virtual Environment variables
SHELL = /bin/bash
PYTHON_VERSION = 3.13
PY = python3
VENV = .venv
BIN=$(VENV)/bin

export BASH_ENV=$(VENV)/bin/activate

$(VENV): pyproject.toml
	@uv self update || true
	@uv venv --python ${PYTHON_VERSION} --python-fetch automatic --python-preference only-managed --link-mode=copy -q
	@uv sync --all-groups --link-mode=copy

test: $(VENV) test-python ## run all tests

test-python: $(VENV) ## run python tests
	pytest --cov --cov-report=term-missing:skip-covered
	
lint: $(VENV) ## Linting - only report issues, don't fix
	ruff check .

data: $(VENV) ## rebuild the dataset with your engine into data_corrected/
	python tools/generate_dataset.py --out data_corrected

compare: $(VENV) ## compare data_cleaned vs data_legacy_clean, then data_legacy_clean vs data_corrected
	python tools/compare_data.py data_cleaned data_legacy_clean
	python tools/compare_data.py data_legacy_clean data_corrected

data-cleaned: $(VENV) ## clean data/ and write to data_cleaned/
	python tools/clean_data.py

profile: $(VENV) ## profile data quality in data/ (or pass FOLDER=data_cleaned etc.)
	python tools/profile_data.py $(FOLDER)

kpis: $(VENV) ## compute KPIs for data_corrected and data_legacy_clean
	python tools/compute_kpis.py

dashboard: $(VENV) ## start the Streamlit dashboard (builds data folders if missing)
	@if [ ! -d data_corrected ]; then $(MAKE) data; fi
	@if [ ! -d data_legacy_clean ]; then $(MAKE) data-legacy; fi
	@if [ ! -d data_cleaned ]; then $(MAKE) data-cleaned; fi
	streamlit run app/main.py

eval: $(VENV) ## run the AI agent eval suite (needs ANTHROPIC_API_KEY)
	python agent/eval.py

check-data: $(VENV) ## validate a raw export: profile, clean, profile again (default: data/)
	python tools/check_data.py $(FOLDER)

data-legacy: $(VENV) ## regenerate data_legacy_clean/ using the original engine at f8ffbca
	@git worktree remove --force /tmp/gr-legacy 2>/dev/null || true
	git worktree add /tmp/gr-legacy f8ffbca
	python /tmp/gr-legacy/tools/generate_dataset.py --out $(CURDIR)/data_legacy_clean
	git worktree remove /tmp/gr-legacy
