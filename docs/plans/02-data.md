# Plan: Step 2 - Data Profiling, Cleaning, and Comparison

## Goal

Produce `data_corrected/` (clean data from the fixed engine), `data_legacy_clean/` (clean data
from the old engine, Eric's original at commit `f8ffbca`), `docs/data_quality.md` (findings
from profiling), and scripts that generate every number in that doc.

---

## Tool: DuckDB

DuckDB runs SQL directly against CSV files. The same queries that profile the data can power
the KPIs in Step 3. No server required. Added as a project dependency.

---

## Sub-steps

### 2.1 Generate the two reference datasets

**Legacy clean (`data_legacy_clean/`):** Use `git worktree` to check out Eric's original
commit `f8ffbca` in a sibling directory. The generator imports `gilded_rose.py` from its own
tree, so it picks up the original engine automatically. No source file is changed.

This commit is the right baseline because `data/` was produced with that engine. Using it
directly means the comparison between `data_cleaned/` and `data_legacy_clean/` does not need
to assume the refactor was identical.

```
git worktree add /tmp/gr-legacy f8ffbca
python /tmp/gr-legacy/tools/generate_dataset.py --out <abs-path>/data_legacy_clean
git worktree remove /tmp/gr-legacy
```

This becomes a Makefile target `gmake data-legacy` so it is one command.

**Corrected (`data_corrected/`):** Already available via `gmake data` (fixed engine, no noise).

Both directories go in `.gitignore` (along with `data_cleaned/`). All three are reproducible
with a single command.

### 2.2 Profile `data/`

Write `tools/profile_data.py`. It opens the three CSVs with DuckDB and runs one SQL check per
rule. Output is printed to stdout, one line per rule, with the count of violations and an
example. The numbers in `docs/data_quality.md` come directly from this output.

Rules to check (from the data dictionary and its notes, not from `generate_dataset.py`):

**items.csv**
- No duplicate `item_id` values.
- `category` is one of the five canonical values: Normal, Aged Brie, Legendary, Backstage Pass,
  Conjured (case-sensitive).
- `units_purchased` >= 1.
- `initial_quality` in [0, 50] for non-Legendary; exactly 80 for Legendary.
- `base_price` > 0, `unit_cost` > 0, `unit_cost` < `base_price`.

**daily_inventory.csv**
- No duplicate (`item_id`, `date`) pairs.
- Every `item_id` exists in `items.csv`.
- Each item has exactly one row per date (30 rows expected per item over 30 days).
- No gap in the date sequence across the whole file.
- `quality` in [0, 50] for non-Legendary; exactly 80 for Legendary.
- `units_on_hand` >= 0.
- `unit_price` matches `base_price * quality / 50` for non-Legendary (within rounding);
  `unit_price` matches `base_price` for Legendary.
- `category` values are canonical (same check as items.csv).
- Items with `quality` = 0 have zero sales on that date (join with sales.csv).
- `units_on_hand` today equals `units_on_hand` yesterday minus `units` sold today (join with
  sales.csv; check day-over-day continuity per item).

**sales.csv**
- No duplicate `sale_id` values.
- Every `item_id` exists in `items.csv`.
- `units` >= 1.
- `revenue` matches `units * unit_price` (within rounding).

For each violation the script reports: rule name, row count, example values.

### 2.3 Document findings in `docs/data_quality.md`

One section per issue found after running the profiler. Each section states:

- Which rule was violated.
- How it was detected (which check in `profile_data.py`).
- Count of affected rows (quoted from script output, not written by hand).
- Decision: recover, flag, or drop - with the reason.

**Cleaning strategy for bad values:** the data contains redundant information - `unit_price`
is derived from `quality`, `sell_in` decreases by 1 per day, `units_on_hand` decreases by
units sold. Where a value is missing or wrong, recover it from the other columns if possible.
Drop a row only if the correct value cannot be recovered.

The specific decisions are written after the profiler runs and we see the actual counts.

### 2.4 Write `tools/clean_data.py`

Applies the decisions from 2.3 to `data/` and writes the result to `data_cleaned/`. The
script prints a summary: how many rows were recovered, corrected, flagged, and dropped.

`data_cleaned/` has the same schema as `data/`. It represents the dirty data with noise
removed and recoverable values restored.

### 2.5 Comparison

Write `tools/compare_data.py`. It takes two dataset directories as arguments and reports, for
each CSV file: rows that match, rows that differ (same key, different values), and rows that
exist on one side only. The key for `daily_inventory.csv` is (`item_id`, `date`); for
`sales.csv` it is (`item_id`, `date`); for `items.csv` it is `item_id`.

Both comparisons are run by `gmake compare` and their output is quoted into
`docs/data_quality.md`.

**Comparison A: `data_cleaned/` vs `data_legacy_clean/`**

Both use the old engine (Eric's original) with no noise. Rows that could not be recovered
during cleaning will appear as "only in data_cleaned/" or be absent entirely, so the report
must show those separately. Expected outcome: all recoverable rows match; unrecoverable rows
show up as one-sided. Any unexpected difference (a row that differs in values, or is missing
when it should have been recovered) means the cleaning missed something or over-corrected.

**Comparison B: `data_legacy_clean/` vs `data_corrected/`**

Same starting items, different engine. Only the Conjured rule changed. Expected differences:

- Conjured quality values: `data_corrected/` has equal or lower values (same on day 1, lower
  as days pass, both reach 0 at the end).
- Because demand drops with quality (data dictionary notes), Conjured items in `data_corrected/`
  sell fewer units on days where quality is lower. So `units_on_hand` and `revenue` in
  `sales.csv` will also differ for Conjured items.
- Zero rows should differ for any non-Conjured item in any column.

Document counts: rows matched, rows differing, rows one-sided, columns affected, items affected.

---

## File layout after this step

```
data/                   - original dirty data, unchanged
data_legacy_clean/      - old engine f8ffbca, no noise (gmake data-legacy); in .gitignore
data_cleaned/           - data/ with noise removed and values recovered (gmake data-cleaned); in .gitignore
data_corrected/         - fixed engine, no noise (gmake data); in .gitignore
tools/profile_data.py   - profiling script (output quoted in docs)
tools/clean_data.py     - cleaning script
tools/compare_data.py   - comparison script (output quoted in docs)
docs/data_quality.md    - findings, decisions, comparisons
```

---

## Makefile targets

- `gmake data-legacy`: runs the worktree approach to generate `data_legacy_clean/`.
- `gmake data`: already exists; regenerates `data_corrected/`.
- `gmake profile`: runs `tools/profile_data.py` against `data/`.
- `gmake data-cleaned`: runs `tools/clean_data.py` to produce `data_cleaned/` from `data/`.
- `gmake compare`: runs `tools/compare_data.py` for both comparisons (A and B).

---

## Commits (one decision each)

1. `.gitignore` updated; Makefile targets `data-legacy`, `data-cleaned`, `compare` added.
2. `tools/profile_data.py` with DuckDB added as dependency - profiling script only, no cleaning
   yet. DuckDB is added here because this is the first script that needs it.
3. `docs/data_quality.md` - profiling results with row counts from the script.
4. `tools/clean_data.py` - cleaning script only, no doc changes.
5. `tools/compare_data.py` - comparison script only, no doc changes.
6. `docs/data_quality.md` updated with cleaning decisions and comparison results.
