# Plan 12 - Deploy to Streamlit Community Cloud

## Problem

The app needs three data folders (data_corrected, data_cleaned, data_legacy_clean)
that are gitignored. On Streamlit Cloud there is no Make, no git history, and the
folders must be built on first run. The data-legacy target currently uses
`git worktree` to check out the original engine at f8ffbca, which will not work
on the cloud (shallow clone, no history).

## Code changes (before deploying)

### 1. Save a copy of the original engine

Create `python/gilded_rose_legacy.py`: the verbatim GildedRose and Item classes
from commit f8ffbca, with a header explaining why the file exists.

### 2. Add a small legacy-data wrapper script

Create `tools/generate_legacy_dataset.py`. It inserts the directory containing
`gilded_rose_legacy.py` at the front of `sys.path` so that
`generate_dataset.py`'s `from gilded_rose import GildedRose, Item` picks up
the legacy engine, then runs `generate_dataset.py --out data_legacy_clean`.
This avoids any changes to `generate_dataset.py` (which came with the assignment).

### 3. Add a startup builder for the cloud

Create `app/build_data.py` that the app calls on startup when any data folder
is missing. It runs three steps (all via subprocess so imports stay clean):

1. `generate_dataset.py --out data_corrected` (current engine)
2. `clean_data.py` (data/ -> data_cleaned/)
3. `generate_legacy_dataset.py` (legacy engine -> data_legacy_clean/)

### 4. Wire it into app/main.py

Before `_load_all_data()`, check whether any folder is missing and call
`build_data.build_all()` if so.

### 5. Update Makefile data-legacy target

Replace the git-worktree trick with the wrapper script:

```makefile
data-legacy: $(VENV)
	python tools/generate_legacy_dataset.py
```

## Streamlit Community Cloud - deployment steps

1. Go to https://share.streamlit.io and sign in with your GitHub account.
2. Click "New app".
3. Pick the fork repo, branch `feat/gilded-rose-solution`, main file `app/main.py`.
4. Under "Advanced settings":
   - Python version: **3.13**
   - Secrets: paste the API key in TOML format:
     ```toml
     ANTHROPIC_API_KEY = "sk-ant-..."
     ```
5. Click "Deploy".

The first cold start will take about a minute while it builds the data.
After 12 hours without visits the app sleeps; the next visit wakes it
(another ~1 minute).

## Dependency resolution

Streamlit Cloud reads `uv.lock` automatically for the dependency list.
No requirements.txt needed. The dev group (pytest, ruff, approvaltests)
will not be installed since `uv sync` without `--all-groups` skips it,
which is what we want.

## Checklist

- [ ] Copy original engine to `python/gilded_rose_legacy.py`
- [ ] Create `tools/generate_legacy_dataset.py` (wrapper)
- [ ] Create `app/build_data.py`
- [ ] Wire build_data into `app/main.py`
- [ ] Update Makefile `data-legacy` target
- [ ] `gmake test` passes
- [ ] Push, deploy on Streamlit Cloud
- [ ] Verify the live app loads and the AI agent works with the secret
