# Step 3: KPIs and Analysis

## Goal

Define 5 KPIs that answer "Was the Conjured supplier a good deal?", compute them
per category on both `data_corrected/` and `data_legacy_clean/`, and identify actionable
conditions for Allison.

## Why dual-dataset

The old engine treated Conjured as Normal (1x decay instead of 2x). That made Conjured
look better than it actually is. Computing each KPI on both datasets shows Allison what
she would have believed vs what is actually true. If a KPI flips from "good" to "bad"
between the two, that is the strongest argument for why fixing the engine mattered.

Quick preview from profiling (Conjured only changes between datasets):

| Conjured metric        | Legacy  | Corrected |
|------------------------|---------|-----------|
| Units sold             | 865     | 560       |
| Revenue (gold)         | 20,106  | 12,976    |
| Units written off (q=0)| 459     | 764       |

The story changes completely.

## Compared to what?

Allison's real question is not just "is Conjured good?" but "is it better than what I
would spend that money on instead?" If she drops Conjured, the gold probably goes to
more Normal items. So the benchmark is Normal, not some abstract standard.

The analysis shows all five categories side by side so Allison can see the full picture.
Normal is the most likely replacement if Conjured is dropped.

## Why per-gold-spent

The categories differ in size (Conjured: 65 lots / ~1,324 units; Normal: 78 lots /
~1,455 units; Aged Brie: 19 lots / ~362 units). Comparing totals is misleading. Every
KPI is normalized per gold invested so categories are comparable regardless of size.

## Profit formula

`profit = revenue - COGS - write-off cost`

Where:
- `COGS = units_sold * unit_cost` (cost of goods that were actually sold)
- `write-off cost = write-off units * unit_cost` (cost of units at quality 0, unsold at EOD)
- Unsold units at quality > 0 are still inventory (an asset, not a cost)
- `profit_per_gold = profit / total_capital_deployed`
- `total_capital_deployed = units_purchased * unit_cost` (all capital put in)

This formula applies consistently across KPI 1 and KPI 5.

## KPI structure: lagging and leading

KPIs 1-4 are lagging: they measure what happened in September. Allison reads them
at the end of the month to evaluate results.

KPI 5 is leading: Allison sees initial_quality on day 1 of a lot's arrival, before it
sells or decays. It predicts whether the lot will make money, so she can act on it
(for example, by setting a contract minimum quality requirement).

---

## KPI 1: Gross profit per gold invested  (lagging)

**Formula:** `(revenue - COGS - write-off cost) / total_capital_deployed`

**Why it matters:** This is the bottom line. Above 0 means the category made money;
below 0 means it lost money. Comparable across categories of different sizes.

**Key edge case:** Unsold sellable stock (quality > 0 at EOD) is excluded from the cost
side. It is still an asset. Only units that were sold or became worthless are counted
as costs against revenue.

**Supporting column:** sell-through rate (units_sold / units_purchased). Not a main KPI
because E&O (KPI 2) says the same thing in gold, but useful for context.

---

## KPI 2: Excess and Obsolescence per gold invested  (lagging)

**Two sub-metrics, both normalized by total capital deployed:**

- `obsolescence_per_gold = SUM(write-off units * unit_cost) / total_capital`
  Obsolescence is permanent: units at quality 0 at EOD cannot recover value.
- `excess_per_gold = SUM(sellable unsold units * unit_cost) / total_capital`
  Excess is tied-up capital: units still sellable at EOD. They might sell in October,
  but they represent capital that did not turn over this month.

**Why this replaces a unit rate:** All other KPIs are in gold per gold. A unit rate
would be inconsistent and harder to compare across categories with different unit prices.

---

## KPI 3: Days of sellable inventory per unit sold  (lagging)

**Formula:** `SUM(units_on_hand WHERE quality > 0) / total_units_sold`

Counts unit-days of sellable inventory and divides by units sold. Analogous to
"days sales of inventory" in quarterly reports.

**Why it matters:** Conjured loses 2 quality per day (4 after sell-by). Every extra day
on the shelf costs more in price erosion for Conjured than for Normal.

**Direction note:** For Normal and Conjured, more days means more value lost. For Aged
Brie, more days means more value gained (aging improves quality). The number is correct
for all categories; the interpretation is reversed for Brie.

---

## KPI 4: Value gained or lost vs arrival price per gold  (lagging)

**Formula:** `(actual_revenue - SUM(units_sold * arrival_price)) / total_capital`

Where `arrival_price = ROUND(base_price * initial_quality / 50.0)` per lot.

**Why arrival price, not base price (quality 50):** Comparing against quality-50 would
penalize Aged Brie (which arrives at low quality and improves) and show a "loss" that
is not one. Using arrival-day quality as the reference gives:
- Negative value for Normal and Conjured: sold below what they were worth on arrival
  (quality decayed before sale).
- Positive value for Aged Brie and Backstage Pass: sold above arrival price (quality
  improved while waiting).
- One formula, correct direction for all categories.

---

## KPI 5: Quality on arrival - Conjured buckets  (leading)

**What it measures:** Profit per gold (KPI 1 formula) for Conjured lots grouped by
initial_quality in fixed buckets. Two bucket widths (5 and 10) confirm the crossover
does not move when bins change.

**Why it is leading:** Allison sees initial_quality the day a lot arrives, before it
sells or decays. If the analysis shows a consistent crossover (below X: loss; above X:
profit), she can write a minimum quality requirement into the next contract.

**Break-even unit cost:** Given the corrected sell-through and revenue, what unit cost
would let Conjured break even? `break_even = total_revenue / total_units_purchased`.
Compare to actual average unit cost to see how much room there is.

---

## What Allison sees: legacy vs corrected

Each KPI is computed on both datasets. Expected pattern:

| KPI | Legacy Conjured | Corrected Conjured | Direction |
|-----|-----------------|-------------------|-----------|
| KPI 1 profit/gold | positive | negative | Flips to loss |
| KPI 2 obsolescence/gold | lower | higher | Worse |
| KPI 2 excess/gold | higher | lower | Less excess (more written off) |
| KPI 3 days/unit sold | lower | higher | Sits longer |
| KPI 4 value change/gold | less negative | more negative | More decay loss |

The other categories do not change between datasets, so they serve as a stable benchmark.

---

## Sulfuras (Legendary)

Shown separately, not in the main comparison. 5 units, no decay, fixed quality 80,
demand near zero. Including it in the benchmark tables would not help Allison decide
about Conjured. Appears in its own section of the output for completeness.

---

## Module structure

**`python/kpis.py`** - one function per KPI, plus `load_connection(data_dir)` and
`sell_through()`. Each function takes a DuckDB connection with items, sales, and
daily_inventory tables already loaded. Returns a list of dicts. No CSV output.
Importable by the dashboard and the AI agent without change.

**`tools/compute_kpis.py`** - loads connections for both datasets, calls the kpis module,
formats and prints the side-by-side comparison. `gmake kpis` runs this.

---

## Implementation plan

1. Write `python/kpis.py` with all KPI functions.
2. Write `tools/compute_kpis.py` to call the module and print results.
3. Add `gmake kpis` target to Makefile.
4. Run `gmake kpis`, verify numbers, confirm quality crossover for Conjured.
5. Write `docs/kpis.md` with KPI definitions and results (separate commit).

**Commits:**
1. Add `python/kpis.py` and `tools/compute_kpis.py` with Makefile target.
2. Add `docs/kpis.md` with results and analysis.
