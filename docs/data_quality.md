# Data Quality Findings

Profiling run against `data/` using `gmake profile` (`tools/profile_data.py`).
Every number here comes from that output.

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

---

## Conjured quality values: not detectable by profiling

The profiler checks static constraints - bounds, formulas, nulls, keys. It cannot detect that
Conjured items in `data/` degrade at the wrong rate (1x instead of 2x) because:

- `data/` was produced with the old engine. All Conjured quality values are in [0, 50] and each
  unit_price correctly reflects the quality on that row. No static rule is broken.
- Adding a rule about day-over-day quality change per category would embed engine logic in the
  profiler, mixing concerns.

The right tool is a comparison against a reference produced by the fixed engine.
Comparison B in step 2.5 (`data_legacy_clean/` vs `data_corrected/`) will show which Conjured
rows differ and by how much.
