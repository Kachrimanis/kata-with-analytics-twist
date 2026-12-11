# Step 3: KPIs and Analysis

## Goal

Define 3-5 KPIs that answer "Was the Conjured supplier a good deal?", compute them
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

Preview of profit per gold invested (corrected data):

| Category       | Cost    | Revenue | Profit/gold |
|----------------|---------|---------|-------------|
| Aged Brie      | 2,172   | 4,014   | +0.85       |
| Backstage Pass | 14,432  | 15,168  | +0.05       |
| Conjured       | 13,380  | 12,976  | -0.03       |
| Legendary      | 1,500   | 1,500   |  0.00       |
| Normal         | 15,526  | 10,096  | -0.35       |

Normal loses more money per gold than Conjured. If Allison replaces Conjured with
Normal, she does worse. This does not mean Conjured is good - it means the bar is low.
The analysis must show all five categories side by side so Allison can see the full
picture, not just Conjured in isolation.

## Why per-gold-spent

The categories differ in size (Conjured: 65 lots / 1,324 units / 13,380g cost; Normal:
78 lots / 1,455 units / 15,526g cost; Aged Brie: 19 lots / 362 units / 2,172g cost).
Comparing totals is misleading. Every KPI is computed per unit of investment (per gold
spent or per unit purchased) so categories are comparable regardless of size.

## KPIs

### KPI 1: Gross profit per gold invested

**What it measures:** For every gold coin Allison spent on a category, how much profit
(or loss) did she get back?

**Formula:** `(total_revenue - total_cost) / total_cost`

Where:
- `total_cost = SUM(units_purchased * unit_cost)` from items.csv
- `total_revenue = SUM(revenue)` from sales.csv

**Why it matters for Allison:** This is the bottom line. A value above 0 means the
category made money; below 0 means it lost money. It is comparable across categories
even though they have different volumes and prices.

**DuckDB query (sketch):**
```sql
SELECT i.category,
       SUM(i.units_purchased * i.unit_cost)       AS total_cost,
       COALESCE(SUM(s.revenue), 0)                 AS total_revenue,
       ROUND((SUM(s.revenue) - SUM(i.units_purchased * i.unit_cost))
             / SUM(i.units_purchased * i.unit_cost), 3) AS profit_per_gold
FROM items i
LEFT JOIN (SELECT item_id, SUM(revenue) AS revenue FROM sales GROUP BY item_id) s
  ON i.item_id = s.item_id
GROUP BY i.category
ORDER BY i.category
```

**Edge cases:**
- Sulfuras (Legendary): 5 units at 300g each, 3 sold at 500g each. Revenue = cost only
  for sold units; 2 units remain unsold but do not decay, so they are not write-offs.
  Include in the table but note Legendary in a footnote.
- Lots bought before Sep 1: cost was incurred before the observation window, but revenue
  falls inside it. This is consistent across categories (most lots were bought Aug 29-Sep 1)
  so it does not bias the comparison.

---

### KPI 2: Sell-through rate

**What it measures:** What fraction of purchased units actually sold during the month?

**Formula:** `total_units_sold / total_units_purchased`

**Why it matters for Allison:** High sell-through means the item moves. Low sell-through
means money tied up in stock that sits on the shelf. Combined with KPI 1, it separates
"profitable because high margin" from "profitable because everything sells."

**DuckDB query (sketch):**
```sql
SELECT i.category,
       SUM(i.units_purchased)                     AS units_purchased,
       COALESCE(SUM(s.units_sold), 0)             AS units_sold,
       ROUND(SUM(s.units_sold) * 1.0
             / SUM(i.units_purchased), 3)          AS sell_through
FROM items i
LEFT JOIN (SELECT item_id, SUM(units) AS units_sold FROM sales GROUP BY item_id) s
  ON i.item_id = s.item_id
GROUP BY i.category
ORDER BY i.category
```

**Edge cases:**
- Aged Brie: 100% sell-through (quality goes up, demand stays high). This is the benchmark.
- Backstage Pass: sells well before the concert, then quality drops to 0 and remaining
  stock is dead. Sell-through rate alone will not capture this risk.
- Sulfuras: 3 out of 5 sold. Very low demand (0.03/day), but no decay. The 2 unsold units
  are still at full quality and can sell next month.

---

### KPI 3: Write-off rate

**What it measures:** What fraction of purchased units ended the month at quality 0 and
unsold, meaning they are a total loss?

**Formula:** `units_at_quality_0_and_unsold / total_units_purchased`

We define a write-off as: on Sep 30, `quality = 0 AND units_on_hand > 0`. These units
cannot sell (the data dictionary says "items with quality 0 do not sell") and have no
recovery path.

**Why it matters for Allison:** This is the cost of fast decay made concrete. A category
can have decent sell-through but still lose money if the unsold stock is worthless.
Write-off rate measures how much of the investment is completely unrecoverable.

**DuckDB query (sketch):**
```sql
SELECT i.category,
       SUM(i.units_purchased)        AS units_purchased,
       COALESCE(SUM(wo.units), 0)    AS units_writeoff,
       ROUND(COALESCE(SUM(wo.units), 0) * 1.0
             / SUM(i.units_purchased), 3) AS writeoff_rate
FROM items i
LEFT JOIN (
  SELECT item_id, units_on_hand AS units
  FROM daily_inventory
  WHERE date = '2026-09-30' AND quality = 0 AND units_on_hand > 0
) wo ON i.item_id = wo.item_id
GROUP BY i.category
ORDER BY i.category
```

**Edge cases:**
- Units unsold at Sep 30 with quality > 0 are not write-offs: they still have value and
  could sell in October. This applies to Sulfuras (quality 80, permanent) and to some
  Normal/Conjured lots bought late in the month.
- Backstage Pass lots whose concert is after Sep 30 also have quality > 0 and are not
  write-offs yet, but they carry a cliff risk (quality drops to 0 on concert day).
  Note this in the analysis but do not count them as written off.

---

### KPI 4: Days of sellable inventory

**What it measures:** On average, how many days does a unit of stock remain on the shelf
in a sellable state (quality > 0) before it is either sold or becomes unsellable?

This is the shelf-time cost metric. For a perishable good whose price drops every day,
time on the shelf is money lost.

**Formula:**

For each lot, compute unit-days of sellable inventory:
```
sellable_unit_days = SUM over all days of: units_on_hand WHERE quality > 0
```
Then: `avg_days_of_inventory = SUM(sellable_unit_days) / total_units_sold`

This is analogous to "days sales of inventory" in quarterly reports:
inventory in unit-days divided by units sold gives average days per unit sold.

If a lot has 20 units on hand for 10 days and sells 10 of them, it contributed
200 unit-days for 10 sales = 20 days per unit sold. High values mean stock sits
too long; low values mean it moves fast.

**Why it matters for Allison:** Conjured items lose 2 quality per day (4 after sell-by).
Every extra day on the shelf costs more in price erosion for Conjured than for Normal.
If Conjured has similar days-of-inventory to Normal, the faster decay means more value
lost per day of shelf time. If Conjured has fewer days (sells faster), the speed might
compensate.

**DuckDB query (sketch):**
```sql
WITH sellable AS (
  SELECT d.item_id, i.category,
         SUM(d.units_on_hand) AS unit_days
  FROM daily_inventory d
  JOIN items i ON d.item_id = i.item_id
  WHERE d.quality > 0 AND d.units_on_hand > 0
  GROUP BY d.item_id, i.category
),
sold AS (
  SELECT item_id, SUM(units) AS units_sold
  FROM sales GROUP BY item_id
)
SELECT s.category,
       SUM(s.unit_days)                              AS total_unit_days,
       COALESCE(SUM(so.units_sold), 0)               AS total_units_sold,
       ROUND(SUM(s.unit_days) * 1.0
             / NULLIF(SUM(so.units_sold), 0), 1)     AS days_per_unit_sold
FROM sellable s
LEFT JOIN sold so ON s.item_id = so.item_id
GROUP BY s.category
ORDER BY s.category
```

**Edge cases:**
- Sulfuras: quality never changes and demand is near zero (0.03/day). Days-of-inventory
  will be enormous. Exclude from comparison or show separately.
- Units still sellable at Sep 30 contribute unit-days but may not sell until October.
  This inflates the metric for all categories equally, so the comparison is still fair.
- Lots bought before Sep 1 with quality already declining on day 1: their initial_sell_in
  and initial_quality vary, but this is consistent across categories.

---

### KPI 5: Value lost to decay per gold invested

**What it measures:** How much revenue was lost because items sold below their base
price, normalized by the cost of buying them.

**Formula:** `(revenue_at_base_price - actual_revenue) / total_cost`

Where:
- `revenue_at_base_price = SUM(units_sold * base_price)` - what we would have earned
  if every unit sold at full quality (quality = 50)
- `actual_revenue = SUM(revenue)` - what we actually earned
- `total_cost = SUM(units_purchased * unit_cost)` from items.csv

The difference is the revenue lost to quality being below 50 at the time of sale.

**Why it matters for Allison:** Even units that sell lose value every day they sit on
the shelf, because quality drops and price drops with it. This KPI captures that hidden
cost. A category with high sell-through but high decay loss is selling a lot of cheap
goods. Combined with KPI 1, it shows whether profit is being eaten by price erosion.

**Interpretation by category:**
- For Normal and Conjured: this is genuine decay loss. Quality starts high and falls,
  so every sale below base_price is money lost to shelf time.
- For Aged Brie: quality starts low and rises, so early sales are below base_price not
  because of decay but because the item has not matured yet. The metric still works
  (it measures the gap between base and actual) but the cause is different. Note this.
- For Backstage Pass: quality rises then drops to 0 at the concert. Sales before the
  concert may be above or below base depending on timing. Sales after the concert are
  impossible (quality = 0).
- For Legendary: quality is always 80, price is always base_price. Decay loss is 0.

**DuckDB query (sketch):**
```sql
SELECT i.category,
       ROUND(SUM(s.units * i.base_price), 2)       AS revenue_at_base,
       ROUND(SUM(s.revenue), 2)                     AS actual_revenue,
       ROUND(SUM(s.units * i.base_price) - SUM(s.revenue), 2) AS value_lost,
       ROUND((SUM(s.units * i.base_price) - SUM(s.revenue))
             / tc.total_cost, 3)                     AS decay_loss_per_gold
FROM sales s
JOIN items i ON s.item_id = i.item_id
JOIN (SELECT category, SUM(units_purchased * unit_cost) AS total_cost
      FROM items GROUP BY category) tc ON i.category = tc.category
GROUP BY i.category, tc.total_cost
ORDER BY i.category
```

**Edge cases:**
- Aged Brie caveat above: label it "maturation gap" in the narrative, not "decay loss."
- Sulfuras: always 0. Exclude from narrative.

---

## What Allison sees: legacy vs corrected

Each KPI is computed on both datasets. Expected pattern:

| KPI | Legacy Conjured | Corrected Conjured | Direction |
|-----|-----------------|-------------------|-----------|
| Gross profit/gold | +0.50 | -0.03 | Flips to loss |
| Sell-through | ~65% | ~42% | Worse |
| Write-off rate | ~35% | ~58% | Worse |
| Days of inventory | Lower (quality lasts longer) | Higher (quality hits 0 sooner) | Worse |
| Decay loss/gold | Lower (slower decay) | Higher (2x decay rate) | Worse |

The legacy data would have told Allison that Conjured is her second-best category
(+0.50 profit/gold, behind only Aged Brie). The corrected data shows it barely breaks
even (-0.03). That is the strongest argument for why fixing the engine mattered.

The other categories do not change between datasets, so they serve as a stable benchmark.
All five categories are shown side by side in every table.

---

## Conditions for renewal

If the answer is "do not renew", Allison needs to know what would change the answer.
If "renew with conditions", she needs the conditions.

**Break-even unit cost:** Given the corrected sell-through and average selling price,
at what unit_cost would Conjured break even on gross profit? This is:
`break_even_cost = total_revenue / total_units_purchased`

**Comparison with alternatives:** Show all five categories side by side on every KPI.
Normal is the most likely replacement if Conjured is dropped, and Normal is worse on
profit/gold (-0.35 vs -0.03). So "drop Conjured" is not obviously better. The analysis
must present this honestly: Conjured is not good, but the alternative may be worse.

**Minimum initial quality:** Show profit/gold for Conjured by initial_quality in fixed
buckets, using two bucket widths (5 and 10) to check that the crossover does not move
when the bins change. Include the number of lots in each bucket so the reader can judge
the sample size.

Preliminary check (from profiling, to be confirmed by the script):

Buckets of 5:
| Quality | Lots | Profit/gold |
|---------|------|-------------|
| 25-29   |    5 | -0.37       |
| 30-34   |   14 | -0.37       |
| 35-39   |   19 | -0.31       |
| 40-44   |   12 | +0.15       |
| 45-49   |   12 | +0.36       |
| 50      |    3 | +2.02       |

Buckets of 10:
| Quality | Lots | Profit/gold |
|---------|------|-------------|
| 20-29   |    5 | -0.37       |
| 30-39   |   33 | -0.33       |
| 40-49   |   24 | +0.26       |
| 50+     |    3 | +2.02       |

Both bucket sizes put the crossover at ~40. Below 40: loss. Above 40: profit.

**Could sell_in explain this instead of quality?** No. The correlation between
initial_quality and initial_sell_in is -0.04 (essentially zero). Average sell_in is
8-9 days across all quality buckets. sell_in does not show a clear pattern of its own
either: the two big buckets (5-9 days: 30 lots, 10-14 days: 29 lots) have similar
average quality (~39 vs ~38) and similar profit/gold (-0.03 vs +0.08). The 0-4 bucket
(5 lots, avg quality 34.6) looks bad (-0.47), but with only 5 lots and lower quality
it could be a quality effect. The 15-19 bucket is 1 lot. No actionable sell_in threshold
emerges from this data.

If the pattern holds in the final numbers, the most actionable condition for Allison
is a minimum quality on delivery (>= 40) in the contract. This does not require a
price change. With 65 lots, the buckets have 12-33 lots each, which is enough to see
a direction but not enough for tight confidence intervals. The plan notes this
limitation honestly.

**Order size:** Smaller orders reduce exposure to write-offs (less capital at risk in
unsold stock). If the write-off rate is the main problem, Allison could negotiate smaller,
more frequent deliveries so stock does not sit as long. This connects directly to KPI 4
(days of inventory): shorter shelf time means ordering closer to when demand is expected.

---

## Implementation plan

1. Write `tools/compute_kpis.py` - a DuckDB script that:
   - Takes a data directory as argument (default: `data_corrected/`)
   - Computes all 5 KPIs per category
   - Prints a summary table (all categories side by side)
   - Outputs a CSV (`kpis.csv`) for the dashboard
2. Run it on `data_corrected/` and `data_legacy_clean/`, save both outputs.
3. Add Conjured quality-bucket sub-analysis: profit/gold by initial_quality in fixed
   buckets of 5 and 10, with lot counts. Also show sell_in has no confounding effect.
4. Write `docs/kpis.md` with the KPI definitions, the numbers from both runs, the
   quality-bucket analysis, and the conditions. Every number comes from script output.
5. Add `gmake kpis` target.

**Commits:**
1. Add `tools/compute_kpis.py` and Makefile target.
2. Add `docs/kpis.md` with results and analysis.

---

## Sulfuras note

Sulfuras is excluded from the category comparison in the narrative. It has 5 units,
no decay, a fixed price, and near-zero demand. Including it would not help Allison
decide about Conjured. It appears in the raw output table for completeness but is not
discussed in the memo.
