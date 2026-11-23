# Data Dictionary

This is a raw export from the Gilded Rose inventory system covering 30 trading days, from
2026-09-01 to 2026-09-30. It is a raw feed and has **not** been cleaned or validated.

## items.csv: one row per stock lot

| Column | Description |
|---|---|
| `item_id` | Unique lot identifier (`GR-0001` and so on) |
| `name` | Item name, as used by the inventory engine |
| `category` | Normal, Aged Brie, Legendary, Backstage Pass, or Conjured |
| `supplier` | Supplier of the lot |
| `purchase_date` | Date the lot was bought |
| `units_purchased` | Units bought |
| `unit_cost` | Purchase cost per unit, in gold |
| `base_price` | Shelf price per unit at quality 50 |
| `daily_demand` | Expected units demanded per day at full quality |
| `initial_sell_in` | `SellIn` on the first day |
| `initial_quality` | `Quality` on the first day |

## daily_inventory.csv: one row per lot per day (start of day)

| Column | Description |
|---|---|
| `date` | Trading day |
| `item_id` | Links to `items.csv` |
| `name`, `category` | Copied from the lot |
| `sell_in` | Days left to sell (negative means past the sell-by date) |
| `quality` | Quality according to the inventory engine |
| `unit_price` | Shelf price that day: `base_price * quality / 50`. Legendary items have a fixed price. |
| `units_on_hand` | Units in stock at the end of the day |

## sales.csv: one row per lot per day with sales

| Column | Description |
|---|---|
| `sale_id` | Sale identifier |
| `date` | Trading day |
| `item_id` | Links to `items.csv` |
| `units` | Units sold |
| `unit_price` | Price per unit |
| `revenue` | `units * unit_price` |

## Notes

- Demand drops as quality drops. Items with quality 0 do not sell.
- Unsold stock with quality 0 is effectively a write-off.
- The values are only as trustworthy as the engine that produced them.
