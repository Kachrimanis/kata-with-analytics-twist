# Step 6: Dashboard redesign

## Problem

The app has grown to 932 lines across 6 tab files. The first tab shows -3.0% while
the memo says 97 gold back per 100. The memo is rendered inside the tab and the
condition repeats below it. The toggle only changes some charts. Dots overlap. There
is custom HTML/CSS the author would struggle to explain. simulator.py is empty.

## Goal

Three tabs that tell one story, in the unit the memo uses: gold back per 100 spent.
Much less code, all native Streamlit, every number from kpis.py.

---

## Unit everywhere

One unit in every user-facing number: **X gold back per 100 gold spent**.
No percentages, no "profit per gold". Prices show 2 decimals.

Conversion lives in one place: `gold_back_per_100(ratio)` in analytics/kpis.py,
with a test. Returns `round(100 * (1 + ratio))`. Every tab and the future agent
call this function instead of doing the math themselves.

---

## New KPI functions (analytics/kpis.py)

**`gold_back_per_100(ratio)`** - converts a profit_per_gold ratio to the user-facing
unit. `gold_back_per_100(-0.03)` returns `97`. Tested.

**`quality_floor_split(conn, floor=40)`** - returns a dict with two sides
(at_or_above, below), each containing:
- lots: count of lots
- profitable_lots: count with profit_per_gold >= 0
- gold_back_per_100: converted via `gold_back_per_100()`

Profit >= 0 gives exactly 19 of 27 above and 11 of 38 below, matching the memo.

Uses the same profit formula as kpi1 but filters by initial_quality >= floor
and < floor. The first tab, the delivery tab, and later the agent all call it.

Test on the existing fixture: C1 (quality 45) is above 40, C2 (quality 25) below.

---

## Shared constants and colors

In a new small file `app/theme.py`:

```python
QUALITY_FLOOR = 40
COLORS = {
    "profit": "#5b7f5b",
    "loss": "#9b5d50",
    "gold": "#C9A227",
    "old_engine": "#999999",
}
```

Green and red mean profit and loss only. The old engine line is grey.

---

## What gets deleted

| File | Reason |
|---|---|
| app/tabs/simulator.py | Empty, nothing uses it |
| app/tabs/kpis.py | Merged into the third tab |
| app/tabs/decision.py | Replaced by renew.py |
| app/tabs/delivery.py | Replaced by check_delivery.py |
| app/tabs/data_quality.py | Replaced by trust.py |
| `_find_crossover` in main.py | Replaced by fixed QUALITY_FLOOR |

---

## What gets dropped from the code

- The legacy/corrected toggle (all tabs show corrected only, except one chart and one table in tab 3)
- MEMO.md rendering inside the app
- All `unsafe_allow_html` and custom HTML/CSS metric cards
- The `_BOOK_SVG` title
- KPI 2, 3, 4 charts (the detail lives in the third tab as tables)
- `_find_crossover` and crossover_quality in the data dict

---

## Tab 1: "Should we renew?"

Layout fits one laptop screen, no scroll.

**Top:** `st.success` with the answer in one sentence: "Renew for one month, only if
every delivery arrives at quality 40 or higher."

**Row of four `st.metric(border=True)` in `st.columns(4)`:**

| Label | Value | Delta | delta_color |
|---|---|---|---|
| Returned per 100 gold | 97 gold | (see below) | - |
| Unsellable stock | 58 of every 100 gold | - | - |
| At quality 40+ vs below | 141 back per 100 | 66 below 40 | off |
| Break-even price | 9.80 gold/unit | We pay 10.11 | off |

For the first metric: "old reports said 150" should not look like a delta with an
arrow. Use `st.caption` or a second line of text below the metric instead, so it
reads as a plain note.

**Two charts side by side in `st.columns(2)`:**

Left: **"Deliveries at 40 or higher made money, below 40 they lost it"** - horizontal
bar, two bars (above/below floor), y axis labels "Quality 40+" and "Below 40",
x = gold back per 100, reference line at 100 (break-even). Number at the end of
each bar. Plain bars, no lollipop.

Right: **"Conjured lost a little, Normal lost more"** - horizontal bar, one bar per
category (not Legendary), x = gold back per 100, reference line at 100. Conjured bar
in gold color, others in grey. Number at the end of each bar.

Both charts use `width="stretch"` (the streamlit 1.68 replacement for
use_container_width, which is deprecated in the docs but does not emit a runtime
warning). Using the new API to stay forward-compatible.

**Bottom:** `st.info` with one sentence: "These numbers come from one month and 65
lots. See the 'How we checked the numbers' tab for how the data was checked."

---

## Tab 2: "Check a new delivery"

Answers the same question as the memo: "at this quality or above, what happened?"

**Top:** `st.number_input` for the arriving quality, default 40, range 1-50.

**Result:** `st.container(border=True)` showing output of quality_floor_split with
the user's input as floor. Three numbers: lots, profitable lots, gold back per 100.
Green container if >= 100 (st.success), red if < 100 (st.error).

**Chart:** scatter plot of all Conjured lots, x = initial_quality, y = gold back
per 100 (converted by gold_back_per_100). Vertical dashed line at the user's chosen
quality. Horizontal line at 100 (break-even).

Overlapping dots: no jitter. Use `mark_circle(opacity=0.6, size=50)` so stacked dots
are visible through transparency. Dots stay at their real quality value.

X axis starts at the minimum Conjured initial_quality in the data, not hardcoded.

---

## Tab 3: "How we checked the numbers"

Can scroll, but sections open and close with `st.expander`.

**Section 1 (open by default):** "Cleaning check"
`st.container(border=True)` with the real comparison: after cleaning, N rows match
the old engine data exactly, M differ, all on Sep 18. This replaces the wrong green
box that said "the only differences are in Conjured (0 rows)".

**Section 2 (open by default):** "The old inventory system"
Decay chart: one Conjured lot, corrected (gold line) vs old engine (grey line).
Title: "The old inventory system applied 1x decay instead of 2x."
Item name comes from the data (not hardcoded as "mana cake").
Below it: table of gold back per 100 per category, old engine vs corrected,
showing only Conjured changed. Use `st.dataframe` with 4 rows (no Legendary).

**Section 3 (collapsed):** "Cleaning rules"
The issue table, in an expander. Leave Sulfuras out of the charts.

**Section 4 (collapsed):** "Engine differences in detail"
The comparison B table (inventory rows, lost/gained sales).

**Section 5 (collapsed):** "All measures side by side"
Tables for KPI 2, 3, 4 (corrected only), no charts. Plain words: unsellable stock,
days on shelf, value gained or lost. No "kpi", "obsolescence", "engine", "bucket".

---

## Data folders

The app needs four folders: `data/` (raw, checked in), `data_corrected/`,
`data_legacy_clean/`, and `data_cleaned/` (for the cleaning check in tab 3).
Currently `gmake dashboard` only builds `data_corrected/` and `data_legacy_clean/`
if missing. Add `data_cleaned/` to the dashboard target in the trust tab commit
(commit 5), so a fresh clone gets a working app with one command.

---

## File list

```
app/
  main.py              ~60 lines   (config, load data, tabs)
  theme.py             ~10 lines   (QUALITY_FLOOR, COLORS)
  tabs/
    __init__.py         0
    renew.py            ~80 lines   (tab 1: verdict, metrics, two charts)
    check_delivery.py   ~70 lines   (tab 2: input, result, scatter)
    trust.py            ~90 lines   (tab 3: cleaning check, decay, tables)
  tests/
    __init__.py         0
    test_app.py         ~50 lines   (3 smoke tests, one per tab)
analytics/
  kpis.py              ~330 lines  (existing + gold_back_per_100 + quality_floor_split)
  tests/
    test_kpis.py       ~260 lines  (existing + tests for new functions)
.streamlit/
  config.toml          keep as is
```

Target: ~360 lines of app code (main + theme + 3 tabs), down from 932.

---

## Commit order

1. Add `gold_back_per_100` and `quality_floor_split` to kpis.py + tests
2. Delete simulator.py (empty file, nothing imports it)
3. Create app/theme.py, rewrite main.py and create renew.py (tab 1), update tests
4. Create check_delivery.py (tab 2), delete old delivery.py, update tests
5. Create trust.py (tab 3), delete old data_quality.py and kpis.py tab, update tests
6. Delete old decision.py, clean up leftover code (`_find_crossover`, unused data keys),
   and extract the shared profit formula in kpis.py (currently duplicated in
   kpi5_quality_buckets, lot_detail, and quality_floor_split) into one CTE or helper
   they all use. Tests must still pass with the same numbers.

Tests pass after every commit. Each tab can be checked in the browser before moving
to the next.
