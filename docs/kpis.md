# KPI Analysis: Conjured Supplier Review

Numbers from `gmake kpis` (`tools/compute_kpis.py`). Every number in this document comes from that script.

Two datasets are compared throughout:
- `data_corrected/`: produced by the fixed engine (Conjured decays 2x per day)
- `data_legacy_clean/`: produced by the original engine (Conjured treated as Normal, 1x decay)

Conjured is the only category affected. All other categories are identical in both datasets and serve as a stable benchmark.

---

## KPIs 1-4: What happened in September (lagging)

### KPI 1: Gross profit per gold invested

**Formula:** `(revenue - COGS - write-off cost) / total capital deployed`

COGS = units_sold * unit_cost per lot. Write-off cost = units at quality 0 unsold at month end * unit_cost. Unsold sellable stock (quality > 0 at EOD) is excluded from the cost side: it is still inventory, not a loss.

**Why it matters:** This is the bottom line. Comparable across categories of different sizes.

| Category | Corrected | Legacy | ST (C) | ST (L) |
|---|---|---|---|---|
| Aged Brie | +0.848 | +0.848 | 100.0% | 100.0% |
| Backstage Pass | +0.051 | +0.051 | 56.6% | 56.6% |
| Conjured | -0.030 | +0.503 | 42.3% | 65.3% |
| Normal | -0.338 | -0.338 | 46.7% | 46.7% |

ST = sell-through (units sold / units purchased), shown as context.

The engine bug made Conjured look like the second-best category (+0.503). With the correct engine it barely breaks even (-0.030). Normal is worse (-0.338), so replacing Conjured with Normal does not improve the portfolio. The only profitable alternatives in this dataset are Aged Brie and Backstage Pass.

---

### KPI 2: Excess and Obsolescence per gold invested

**Formula:**
- `obsolescence = cost of quality-0 unsold stock at EOD / total capital`
- `excess = cost of quality>0 unsold stock at EOD / total capital`

Obsolescence is a permanent loss: quality-0 items cannot sell. Excess is tied-up capital that might sell next month. Both are fractions of total capital deployed.

**Why it matters:** A category can look OK on KPI 1 but have most of its capital locked in dead stock. This shows where the money went.

| Category | obs (C) | obs (L) | exc (C) | exc (L) |
|---|---|---|---|---|
| Aged Brie | 0.000 | 0.000 | 0.000 | 0.000 |
| Backstage Pass | 0.434 | 0.434 | 0.000 | 0.000 |
| Conjured | 0.577 | 0.351 | 0.000 | 0.000 |
| Normal | 0.519 | 0.519 | 0.012 | 0.012 |

Conjured obsolescence jumps from 0.351 (legacy) to 0.577 (corrected): 57.7 cents of every gold invested becomes worthless unsold stock. This is the main driver of the KPI 1 loss.

Backstage Pass obsolescence (0.434) is structural: once the concert sell-by date passes, all remaining stock drops to quality 0. Normal (0.519) is high for the same reason as Conjured: slow-moving lots sit until quality hits 0.

Aged Brie is the reference: zero obsolescence, zero excess, 100% sell-through.

---

### KPI 3: Days of sellable inventory per unit sold

**Formula:** `SUM(units_on_hand WHERE quality > 0, across all days) / units_sold`

Analogous to days sales of inventory. Higher means stock sits longer before selling or expiring.

**Direction note:** For Aged Brie, more days on the shelf means more value gained (quality improves while waiting). For all other categories, more days means more value lost.

**Why it matters for Conjured:** Items that decay 2x faster per day lose more per day on the shelf. If Conjured sits as long as Normal, its price erodes twice as fast.

| Category | Corrected | Legacy |
|---|---|---|
| Aged Brie | 12.4 | 12.4 (direction reversed) |
| Backstage Pass | 17.0 | 17.0 |
| Conjured | 23.6 | 19.4 |
| Normal | 30.4 | 30.4 |

Corrected Conjured shows a higher ratio (23.6) than legacy (19.4) even though items die faster. A query on both datasets gives the breakdown: corrected has 13,199 unit-days / 560 units sold; legacy has 16,747 unit-days / 865 units sold. Both numerator and denominator shrank, but units sold dropped 35% while unit-days dropped only 21%.

The reason: with faster decay, lots reach quality 0 sooner. The days that disappear are the late ones, when few units remain on hand. Those late days contribute few unit-days each but still generate some sales. Removing days with a below-average unit-days-per-sale ratio raises the overall average. The 23.6 vs 19.4 figure does not mean Conjured stock sits idle longer in absolute terms; it means the late-stage trickle of sales is gone in the corrected data, which raises the ratio arithmetically.

Normal is still the worst at 30.4 days.

---

### KPI 4: Value gained or lost vs arrival price per gold invested

**Formula:** `(revenue - SUM(units_sold * arrival_price)) / total capital`

Where `arrival_price = ROUND(base_price * initial_quality / 50, 2)` per lot (2 decimal places, matching the price formula). For Legendary, `arrival_price = base_price` (Sulfuras uses fixed pricing, not quality-proportional).

Compares actual revenue to what the same units would have earned if they had sold at their day-1 quality. Negative means quality decayed before sale. Positive means quality improved while waiting (Aged Brie, Backstage Pass).

**Why it matters:** Even units that do sell lose value every day they sit. This measures that erosion relative to what the lot was worth on arrival.

| Category | Corrected | Legacy |
|---|---|---|
| Aged Brie | +1.077 | +1.077 |
| Backstage Pass | +0.406 | +0.406 |
| Conjured | -0.323 | -0.467 |
| Normal | -0.220 | -0.220 |

The corrected Conjured value (-0.323) is less negative than legacy (-0.467). This is not a contradiction. With the correct engine, more Conjured units hit quality 0 without selling; those units do not enter this KPI (only sold units count). The 560 units that did sell under the corrected engine did so earlier, while quality was still relatively high. Legacy sold 865 units, but many at later, lower-quality prices, accumulating more total decay loss per gold invested. KPI 1 and KPI 2 show where the corrected engine actually performs worse: more capital becomes worthless write-offs, not more decay on the units that sold.

---

## KPI 5: Quality on arrival (leading indicator)

KPIs 1-4 can only be read at the end of the month. KPI 5 is observable on day 1 of each lot's arrival, before any unit has sold or decayed.

**Formula:** same as KPI 1, Conjured only, grouped by initial_quality bucket. Numbers are from the corrected dataset; the legacy dataset does not apply (the leading indicator predicts what will happen under the correct engine).

Buckets of 5:

| Quality on arrival | Lots | Profit per gold |
|---|---|---|
| 25-29 | 5 | -0.373 |
| 30-34 | 14 | -0.371 |
| 35-39 | 19 | -0.309 |
| 40-44 | 12 | +0.146 |
| 45-49 | 12 | +0.360 |
| 50-54 | 3 | +2.023 |

Buckets of 10:

| Quality on arrival | Lots | Profit per gold |
|---|---|---|
| 20-29 | 5 | -0.373 |
| 30-39 | 33 | -0.334 |
| 40-49 | 24 | +0.259 |
| 50-59 | 3 | +2.023 |

Both bucket widths put the crossover between 39 and 40. Lots arriving below 40 lose money. Lots arriving at 40 or above make money. The crossover does not shift when the bin size changes.

---

## Break-even cost and the quality condition

Break-even unit cost: **9.80 gold** (actual average: 10.11 gold).

At 9.80 gold per unit the gross profit on Conjured would be exactly zero. The gap is only 3% below the current price, so a small price renegotiation could eliminate the KPI 1 loss. But break-even means profit/gold = 0. The same capital in Aged Brie returns +0.848 per gold. A price cut does not make Conjured competitive; it only reduces the loss.

The quality condition (minimum initial_quality >= 40 in the contract) is a stronger fix because it selects lots that actually make money (+0.146 to +2.023), not just lots that lose less. It is also verifiable on day 1, before any unit has sold. If Allison can negotiate this into the contract, the break-even question becomes secondary.

---

## Sulfuras (Legendary)

Shown separately. Five units at 300 gold each, quality always 80, demand near zero (3 of 5 sold in September).

| KPI | Value (corrected) |
|---|---|
| KPI 1 profit/gold | +0.400 |
| KPI 2 obsolescence/gold | 0.000 |
| KPI 2 excess/gold | 0.400 |
| KPI 3 days/unit sold | 37.0 |
| KPI 4 value change/gold | 0.000 |

Sulfuras sold at base_price (500 gold). The formula uses base_price as arrival_price for Legendary, so the value change is correctly zero: no decay, sold exactly at the price it arrived at.

Sulfuras is not part of the Conjured comparison. Including it in the benchmark tables would not help Allison decide about the Conjured contract.

---

## Limits

- One month of data (September 2026). These KPIs describe one period, not a stable trend.
- 65 Conjured lots. The quality buckets have between 3 and 33 lots each. The crossover at 40 is consistent across two bucket widths, but the small bucket sizes (especially 25-29 with 5 lots and 50-54 with 3) are not large enough to put tight confidence intervals on the profit estimates. They show a direction, not a precise number.
- The break-even cost and the quality threshold are decision inputs. If the supplier delivers a different quality mix next month, the KPI 1 outcome for Conjured will shift proportionally.
