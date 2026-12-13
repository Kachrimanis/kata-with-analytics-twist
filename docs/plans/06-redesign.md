# Step 6: Dashboard redesign

## Problem

The app has grown to 932 lines across 6 tab files. The first tab shows -3.0% while
the memo says 97 gold back per 100. The memo is rendered inside the tab and the
condition repeats below it. The toggle only changes some charts. Dots overlap. There
is custom HTML/CSS the author would struggle to explain. simulator.py is empty.

## Goal

Four tabs that tell one story, in the unit the memo uses: gold back per 100 spent.
Much less code, all native Streamlit, every number from kpis.py.
Each tab answers one question.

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
| app/tabs/delivery.py | Replaced by quality.py |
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

## Tab 2: "What quality to ask for?"

The tab answers: which minimum quality should Allison ask the supplier for?
All 65 conjured lots were purchased Aug 29 - Sep 1 and sold during September.
quality_floor_split mixes in the good lots at or above the floor, so at floor=30
the result includes the profitable 40-50 lots and looks better than it is.
For one delivery the rule is simple: 40 or higher, accept it.
But the real value of this tab is showing what minimum to negotiate now and at the
month-end review.

The pattern holds for both products at different prices (Mana Cake at 9 gold,
Healing Draught at 12 gold), so it is about quality, not about which product.
The tab shows the per-product split to make that argument.

### KPI change

`quality_floor_split` gets an optional `product` parameter (default None = all).
When set, filters by `i.name = product`. Test: fixture item C1 (ConjHigh, q=45)
filtered by product='ConjHigh' returns 1 lot at_or_above, 0 below.

### Layout

**Top:** short text explaining the tab, no sentence about September deliveries.

**Number input** for the minimum quality, default 40, range 1-50.

**Two cards** next to the input, from quality_floor_split with the chosen floor:
at-or-above and below. Same card style as tab 1 (st.metric with border=True).
Green border color if gold_back >= 100, red if below. Shows gold back per 100
and "X of Y lots made money". No st.success/st.info/st.error.

**Small table or chart** with the same split per product (Mana Cake and Healing
Draught), so Allison sees the 40 holds for both.

**Scatter chart** of every conjured lot: x = initial quality on arrival,
y = gold back per 100 for that lot. Green dots made money, red lost.
Horizontal dashed line at 100 (break-even), vertical dashed line at the chosen
minimum quality. X axis shows the full range with padding on both sides so dots
at the edges are not cut off.

Reuse the shared chart code from renew.py (the _bar_chart and break-even line
pattern move to a shared place both tabs import).

Chart title as bold markdown text above the chart, not inside altair.
Tooltips use plain words Allison understands, no code names.
No "deliveries arriving at quality 40 or above were mostly profitable" sentence.

---

## Tab 3: "The five measures"

An interviewer will look for the KPIs, so they get their own tab instead of being
hidden in a section. Five numbered sections, one per measure, plain names.

**Top line:** Sulfuras excluded from charts (never loses quality, rarely sells),
with its own numbers (140 gold back, 37 days, no value change). Same line says
Conjured is shown in gold, other categories in grey.

**Colors:** Every chart on this tab uses gold for Conjured and grey for the rest.
No green/red bars: the reference line (100 or zero) shows good vs bad. No
st.success, st.info, st.error.

**Layout per section:** `st.columns([1, 2])`. Left: 1-2 sentences on what it
measures and why it matters, plus a caption saying lagging or leading. Right:
one horizontal bar chart with the four non-Legendary categories, Conjured in
gold, rest grey, value label at end of each bar. Chart title as bold text above
the chart, stating the conclusion.

No toggle (old/corrected engine goes in tab 4). No tables under charts. No
numbers computed in the app: everything from kpis.py functions.

**Section 1: "Gold back per 100 spent"** (KPI 1, lagging)
Horizontal bar, x = gold back per 100 spent, break-even line at 100.
Title: "Aged Brie returned the most, Normal lost the most."

**Section 2: "Unsellable stock"** (KPI 2, lagging)
Shows only obsolescence (quality-0 dead stock) because unsold sellable stock was
close to zero everywhere (said in the text). Horizontal bar, x = unsellable per
100 gold invested. No break-even line.
Title: "Conjured had the most dead stock, Aged Brie had none."

**Section 3: "Days on the shelf"** (KPI 3, lagging)
Horizontal bar, x = days per unit sold. Text notes that for Aged Brie and
Backstage Pass more days can mean more value gained; for Conjured and Normal
more days means more value lost.
Title: "Normal stock sat the longest, Aged Brie the shortest."

**Section 4: "Value gained or lost since arrival"** (KPI 4, lagging)
Diverging horizontal bar centered at zero, x = gained or lost per 100 compared
to day-one value (not per gold invested: this compares to arrival value, not
purchase cost). Text notes this only counts units that sold; units that went bad
show up in measure 2.
Title: "Aged Brie gained the most, Conjured lost the most."

**Section 5: "Quality on arrival"** (KPI 5, leading)
No chart. One line across full width: on average, Conjured lots at quality 40+
made money, below 40 they lost it. Notes that this applies to Conjured because
that is the decision; for Aged Brie quality goes up with time so the same
threshold would not apply. Points to the "What quality to ask for?" tab.

---

## Tab 4: "Can we trust the data?"

The cleaning check and old engine bug, so the interviewer can see how the data
was validated.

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

---

## Data folders

The app needs four folders: `data/` (raw, checked in), `data_corrected/`,
`data_legacy_clean/`, and `data_cleaned/` (for the cleaning check in tab 4).
Currently `gmake dashboard` only builds `data_corrected/` and `data_legacy_clean/`
if missing. Add `data_cleaned/` to the dashboard target in the trust tab commit
(commit 6), so a fresh clone gets a working app with one command.

---

## File list

```
app/
  main.py              ~60 lines   (config, load data, tabs)
  theme.py             ~10 lines   (QUALITY_FLOOR, COLORS)
  charts.py            ~80 lines   (shared bar_chart, breakeven lines)
  tabs/
    __init__.py         0
    renew.py            ~80 lines   (tab 1: "Should we renew?")
    quality.py          ~90 lines   (tab 2: "What quality to ask for?")
    measures.py         ~80 lines   (tab 3: "The five measures")
    trust.py            ~70 lines   (tab 4: "Can we trust the data?")
  tests/
    __init__.py         0
    test_app.py         ~50 lines   (smoke tests, one per tab)
analytics/
  kpis.py              ~330 lines  (existing + gold_back_per_100 + quality_floor_split)
  tests/
    test_kpis.py       ~260 lines  (existing + tests for new functions)
.streamlit/
  config.toml          keep as is
```

Target: ~400 lines of app code (main + theme + charts + 4 tabs), down from 932.

---

## Commit order

1. Add `gold_back_per_100` and `quality_floor_split` to kpis.py + tests
2. Delete simulator.py (empty file, nothing imports it)
3. Create app/theme.py, rewrite main.py and create renew.py (tab 1), update tests
4. Add optional `product` parameter to `quality_floor_split` + test,
   create quality.py (tab 2: "What quality to ask for?"), delete old delivery.py,
   update tests
5. Create measures.py (tab 3: "The five measures"), delete old kpis.py tab, update tests
6. Create trust.py (tab 4: "Can we trust the data?"), delete old data_quality.py,
   update tests
7. Delete old decision.py, clean up leftover code (`_find_crossover`, unused data keys),
   and extract the shared profit formula in kpis.py (currently duplicated in
   kpi5_quality_buckets, lot_detail, and quality_floor_split) into one CTE or helper
   they all use. Tests must still pass with the same numbers.

Tests pass after every commit. Each tab can be checked in the browser before moving
to the next.
