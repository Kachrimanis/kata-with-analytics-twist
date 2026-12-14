# Solution

## Start here

- [MEMO.md](MEMO.md): the recommendation for Allison, one page.
- [Live dashboard](https://gilded-rose-ledger.streamlit.app): the app sleeps after 12 hours without visits, so the first visit takes about a minute to wake up.
- [docs/approach.md](docs/approach.md): what I did at each step and why.

## How to run it

```bash
make               # create the venv
make test          # run all tests
make data          # rebuild data_corrected/ from the engine
make dashboard     # start the Streamlit app locally (builds what's missing)
make check-data    # profile and clean a raw export like data/, then profile again
```

On macOS the built-in `make` is too old to activate the venv. I used `gmake` from Homebrew (`brew install make`).

The AI agent needs an Anthropic API key in `.env` (see [.env.example](.env.example)). Everything else works without it.

## How to review it

- Every step has a plan in [docs/plans/](docs/plans/). I read each plan before writing any code.
- Small commits, one decision each, all tests pass before every commit.
- CI runs on every push: build data, lint, test, check data.
- The agent eval report is in [agent/eval_report.md](agent/eval_report.md): 21 questions, 3 runs each, all passed.
- The AI conversation history is not in the repo (.gitignore excludes it). I send it by email.

## What's where

```
python/          engine: the refactored gilded_rose.py and its tests
data/            raw export from the legacy system (provided, not modified)
data_cleaned/    data/ after fixing duplicates, nulls and out-of-range values
data_legacy_clean/  clean run of the old engine, no noise, for comparison
data_corrected/  clean run of the new engine, the dataset the analysis uses
analytics/       KPI queries and their tests
app/             Streamlit dashboard
agent/           AI agent: tools, system prompt, eval harness and report
bonus/rdf/       RDF engine (passes the same tests) and SPARQL KPIs
tools/           generate_dataset.py and data-quality checks
docs/            approach, plans, decisions, data quality notes
```

## The four versions of the data

The data folders confused me at first, so here is what each one is:

1. **data/** - the raw feed from Leeroy's system. Has duplicates, nulls, out-of-range values, a missing day, and Conjured quality calculated with the wrong rule. This is the assignment input, not modified.
2. **data_cleaned/** - data/ after fixing the quality issues (duplicates removed, nulls recovered, etc.). Still has the wrong Conjured rule baked in, because cleaning can't fix a wrong engine.
3. **data_legacy_clean/** - a clean run of the old engine without the injected noise. Used to verify that the cleaning in step 2 recovered the right values.
4. **data_corrected/** - a clean run of the new engine with the Conjured rule fixed. This is the dataset the KPIs, the dashboard and the memo use.

## The agent

The agent answers plain-English questions about the data using Claude with tool use. It has 10 tools: eight KPI functions from `analytics/kpis.py`, a read-only SQL tool for ad-hoc queries, and a `cannot_answer` tool for refusing out-of-scope questions.

Guardrails:

- The first API call uses `tool_choice: any`, so the model must call a tool before answering. No answer comes from the model alone.
- Every number in the answer is checked against the tool outputs. This runs on every answer in the app, not only in the eval.
- The SQL tool runs on a DuckDB connection with `enable_external_access = false`, so it cannot read files, the network, or the `.env`.
- SQL is limited to SELECT statements, 200 rows, and a 5-second timeout.
- The agent stops after 10 tool calls.

Limits:

- The number check sees that a number came from a tool, not that it was placed on the right category. A wrong label with a right number would pass.
- 21 questions is a small eval set. It covers the KPIs, SQL, refusals and edge cases, but a production agent would need more.

Eval result: 21/21 passed, 98.6% of numbers verified. The 4 unverified numbers were lot counts the agent added up itself (27 + 38 = 65 total lots) instead of reading the total from a tool.

## Next steps

- The tool definitions in `agent/tools.py` repeat a lot of structure. A table or decorator would be cleaner.
- `sys.path` hacks in the app and agent could go away with a proper package setup (pyproject.toml entry points).
- One month of data is thin. A second month would confirm whether the quality-40 threshold holds or was luck.

## Screenshots

See [docs/screenshots/](docs/screenshots/).
