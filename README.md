**This fork has my solution.** The original assignment is below.

[![CI](https://github.com/Kachrimanis/kata-with-analytics-twist/actions/workflows/ci.yml/badge.svg)](https://github.com/Kachrimanis/kata-with-analytics-twist/actions/workflows/ci.yml)

[SOLUTION.md](SOLUTION.md) - how to run and review it | [Live dashboard](https://gilded-rose-ledger.streamlit.app) | [MEMO.md](MEMO.md) - the recommendation for Allison

---

# Kata with Analytics Twist

The Gilded Rose Refactoring Kata, turned into a business case.

Based on: https://github.com/emilybache/GildedRose-Refactoring-Kata

## The Business Question

Allison, the innkeeper of the Gilded Rose, signed a new supplier last month: the
**Arcane Conjurers Guild**, which delivers *Conjured* items. The contract is up for renewal.

> **"Was the Conjured supplier a good deal, and should we renew the contract?"**

Allison wants a recommendation she can act on, backed by numbers she can trust.

You get 30 days of trading data in [`data/`](data/), exported from the inn's inventory system.

## Read This First: Can You Trust the Data?

The dataset was produced by **Leeroy's legacy inventory system**, the code in
[`python/gilded_rose.py`](python/gilded_rose.py). Every quality value, price and sale in
`data/` comes from that engine.

> **Warning:** If your analysis relies on data you have not verified against the
> [requirements](GildedRoseRequirements.md), your conclusion is likely to be wrong.
> **Solving the kata is not optional.** It is how you get a dataset you can stand behind.

The raw export also contains the usual problems of a real data feed. Finding and handling
them is part of the job.

## Your Tasks

### 1. Fix the engine (required)
- Refactor `python/gilded_rose.py` so it is maintainable.
- Implement the **Conjured** requirement.
- Write meaningful unit tests, and make sure all tests pass.
- Do not modify the `Item` class (see the kata rules).
- **Strong bonus points:** solve the kata *as RDF*. Represent the items as triples and apply
  the update rules on the graph, for example with SPARQL UPDATE, using the scaffolding in
  [`bonus/rdf/`](bonus/rdf/). See [Bonus](#bonus-strong-bonus-points).

### 2. Build a dataset you can trust (required)
- Rebuild the data with **your** engine:
  ```bash
  python tools/generate_dataset.py --out data_corrected
  ```
- Profile the raw export in `data/` and describe every data quality issue you find, and how
  you handled it.
- Explain what changed between the provided data and your corrected data, and why it matters.

### 3. Analysis and KPIs (required)
- Define 3 to 5 KPIs that answer the business question, for example margin, sell-through,
  write-off rate, or value lost to decay. Explain why you chose each one.
- Compare the Conjured supplier with the other categories.

### 4. Dashboard (required)
- Build a small dashboard in any tool you like: Power BI, a Jupyter notebook, Streamlit,
  Databricks (Community Edition), and so on.
- If your tool produces a binary file, also add screenshots or an export.

### 5. Recommendation memo (required)
- Write one page (`MEMO.md`) for Allison: the decision, the supporting KPIs, the risks, and
  the next steps. Use business language, not code.

### Bonus: Strong Bonus Points
- **RDF:** solve the kata and/or model the dataset as RDF, using the scaffolding in
  [`bonus/rdf/`](bonus/rdf/). Use SPARQL for your KPIs. This earns **strong bonus points**.
- **AI agent:** build a small assistant that answers plain-English questions about the data,
  for example "Which category loses the most value per day?". Show how you keep its answers
  grounded and verifiable.
- **Engineering hygiene:** CI pipeline, pre-commit hooks, type hints, test coverage.

There is no single correct answer. We are interested in your reasoning, your trade-offs, and
how clearly you communicate them.

## Using AI Tools: You Own Every Line

**AI assistants are welcome**, for example GitHub Copilot, ChatGPT, Claude, and similar tools.

However, **you own every single line** you hand in, whether it is code, a query, a KPI
definition, or a sentence in the memo. In the follow-up session we will:
- ask you to walk us through your solution,
- point at any line and ask you to explain it,
- ask you to make a small change live.

Please include your AI conversation history (for example `ai-conversation.md`). It helps us
understand how you work, and we learn from it as well.

## Prerequisites

- **Windows:** WSL (https://learn.microsoft.com/windows/wsl/install), Ubuntu 22.04 or later.
- **Git**, **Make**, and **uv** (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
- An IDE of your choice. VSCode is recommended.

## Getting Started

```bash
git clone https://github.com/ESaive/kata-with-analytics-twist.git
cd kata-with-analytics-twist
make            # create the virtual environment
make test       # run the tests (both fail at the start: a placeholder test, and an approval test you approve yourself)
make data       # rebuild data_corrected/ from your engine
```

## Project Structure

```
.
├── python/
│   ├── gilded_rose.py           # Legacy engine (refactor me)
│   ├── texttest_fixture.py      # Fixture for the approval test
│   └── tests/                   # Unit and approval tests
├── data/                        # 30-day raw export from the legacy system
│   └── DATA_DICTIONARY.md
├── tools/generate_dataset.py    # Rebuilds the dataset with your engine
├── bonus/rdf/                   # RDF schema and store skeleton (strong bonus)
├── GildedRoseRequirements.md    # Business rules: the source of truth
└── README.md
```

## Questions?

Contact the repository owner. Good luck!
