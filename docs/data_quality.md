# Data Quality Findings

Profiling run against `data/` using `gmake profile` (`tools/profile_data.py`).
Every number here comes from that output or from `gmake compare`.

---

## Issues found

| Issue | Rule | Rows | Columns | Example |
|---|---|---|---|---|
| Duplicate inventory rows | inv: no duplicate (item_id, date) | 12 | item_id, date | GR-0022, 2026-09-11 |
| Quality > 50 for non-Legendary | inv: quality in [0,50] for non-Legendary | 6 | quality | GR-0162, 2026-09-23, quality=63 |
| Legendary quality != 80 | inv: quality = 80 for Legendary | 1 | quality | GR-0025, 2026-09-01, quality=79 |
| Negative units_on_hand | inv: units_on_hand >= 0 | 4 | units_on_hand | GR-0159, 2026-09-17, units_on_hand=-1 |
| Missing values | inv: quality/sell_in/unit_price is not null | 14 | quality, sell_in, unit_price | GR-0154, 2026-09-16, quality=null |
| Inconsistent category spelling | inv: category is canonical | 12 | category | GR-0187, 2026-09-30, Backstage-Pass |
| Missing day in date sequence | inv: no gap in date sequence | 1 gap | date | 2026-09-19 follows 2026-09-17 |
| Duplicate sale row | sales: no duplicate sale_id | 1 | sale_id | S-001359 appears twice |
| unit_price disagrees with quality | inv: unit_price formula for non-Legendary | 6 | unit_price | GR-0162, 2026-09-23, unit_price=7.7 expected=44.1 |
| Inventory continuity breaks | inv: units_on_hand = prev - sold | 8 | units_on_hand | GR-0040, 2026-09-15 |

---

## Notes

**Missing values (14 rows):** quality is null in 4 rows, sell_in in 6 rows, unit_price in 4 rows.
Each affected row has exactly one missing field.

**Category misspellings (12 rows):** three variants observed - `Backstage-Pass` (6 rows),
`CONJURED` (3 rows), `aged brie` (3 rows).

**unit_price vs quality (6 rows):** quality is the corrupted field. Unit_price is internally consistent
with a lower, valid quality. For example GR-0171 has quality=63, but its unit_price=24.5 with
base_price=35 implies quality=35. These are the same 6 rows as the quality-out-of-range issue above.

**Inventory continuity breaks (8 rows):** 7 of the 8 stem from the 4 negative stock rows. Each
negative stock row is a direct violation (4 rows), and the following day each one also fails because
the LAG window carries the negative value forward as the previous balance (3 cascades - GR-0159 on
Sep 17 has no cascade because Sep 18 is absent). The remaining 1 row is GR-0040 on Sep 15: the
duplicate sale S-001359 is for this item on this date, so the continuity check counts 2 units sold
instead of 1, making the expected balance wrong. The actual inventory value is correct.

**Sep 18 is a full-day outage:** no item has a row for that date. The check "each item appears on
every date present in the file" shows zero violations, confirming it is not individual missing rows.
See the Sep 18 section below for the cleaning decision.

---

## Cleaning decisions

Applied by `tools/clean_data.py` (`gmake data-cleaned`). Duplicates are removed first so the
stock recovery counts only real sales.

| Issue | Rule in script | Source |
|---|---|---|
| Duplicate inventory rows | dedup_inventory | Data dictionary: one row per lot per day |
| Duplicate sale | dedup_sales | sale_id uniquely identifies a transaction |
| Category misspelling | category_from_items | Data dictionary: inventory category comes from the lot; items.csv had no profiling issues |
| Quality > 50 or null | quality_from_price | A1 (see below): the price implies a valid whole-number quality in [0, 50] |
| Legendary quality != 80 | legendary_quality | Requirements: Sulfuras quality is always exactly 80 |
| unit_price null | unit_price_from_quality | Data dictionary: unit_price = round(base_price * quality / 50, 2); Legendary = base_price |
| sell_in null | sell_in_from_prev | sell_in decreases by 1 per day; Legendary is unchanged; first date uses initial_sell_in from items.csv |
| Negative units_on_hand | stock_from_prev | A2 (see below) |
| unit_price mismatch (secondary) | Resolved by quality_from_price | quality is the corrupted field; unit_price was already correct |
| Continuity breaks (secondary) | Resolved by dedup + stock_from_prev | Secondary effects of duplicates and negative stock |
| Sep 18 | Not filled | See below |

**A1:** When quality and unit_price disagree for a non-Legendary item, unit_price is correct.
The quality it implies (round(unit_price * 50 / base_price)) is always a whole number in [0, 50].

**A2:** Stock changes only through sales - no restocking or returns during the month.
This holds on every row not affected by the negative-stock noise.

---

## Sep 18

September 18 is not filled in `data_cleaned/` for two reasons:

1. Recovery would require estimating quality, sell_in, and units_on_hand from adjacent days.
   The estimates would be guesses, not data.
2. The inventory rows for Sep 18 are missing, but 45 sales records for that day are present
   in `sales.csv`. Units sold and revenue for Sep 18 are complete; only the stock snapshot
   is missing.

---

## Comparison results

Run with `gmake compare` (`tools/compare_data.py`).

### A: data_cleaned vs data_legacy_clean

| Table | Matched | Differing | Left-only | Right-only |
|---|---|---|---|---|
| items | 200 | 0 | 0 | 0 |
| daily_inventory | 5800 | 0 | 0 | 200 |
| sales | 1699 | 0 | 0 | 0 |

Right-only 200 = Sep 18 rows in data_legacy_clean; absent from data_cleaned as expected.
Every recoverable row matches the original clean simulation output exactly.
This confirms both A1 and A2: the values we recovered are what the engine would have produced.

### B: data_legacy_clean vs data_corrected

| Table | Matched | Differing | Left-only | Right-only |
|---|---|---|---|---|
| items | 200 | 0 | 0 | 0 |
| daily_inventory | 4150 | 1850 | 0 | 0 |
| sales | 1106 | 360 | 233 | 3 |

All 1850 differing inventory rows are Conjured; zero for every other category.
Columns affected: quality and unit_price (1475 rows each - same rows, price follows quality),
units_on_hand (1326 rows - fewer than quality rows because stock only diverges after the first
missed sale).

All sales differences are also Conjured only:
- 233 left-only (legacy sold, corrected did not): 110 because quality was already 0 in
  corrected on that day (no sale possible); 123 because lower quality meant lower demand
  and no sale that day.
- 3 right-only (corrected sold, legacy did not): legacy had sold out of stock on those days;
  corrected still had stock because it had sold less in earlier days due to lower quality.
- 360 differing: both sold something, but at different quality and price, so units, unit_price,
  and revenue all differ.

---

## Conjured quality values: not detectable by profiling

The profiler checks static constraints - bounds, formulas, nulls, keys. It cannot detect that
Conjured items in `data/` degrade at the wrong rate (1x instead of 2x) because:

- `data/` was produced with the old engine. All Conjured quality values are in [0, 50] and each
  unit_price correctly reflects the quality on that row. No static rule is broken.
- Adding a rule about day-over-day quality change per category would embed engine logic in the
  profiler, mixing concerns.

Comparison B (`data_legacy_clean/` vs `data_corrected/`) is the right tool, and its results
are in the section above.
