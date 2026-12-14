# Eval report

Run: 2026-12-14 12:24
Model: claude-haiku-5-5
Runs per question: 3

Questions: 17 | Passed 3/3: 17 | Partial: 0 | Failed: 0

Numeric correct: 11/11 (all runs)
Refusals correct: 3/3 (all runs)
Open-ended correct: 3/3 (all runs)
Numbers verified: 163/163 (100.0%)

---

## kpi_profit_conjured [PASS]

**Question:** How much gold does Conjured return per 100 spent?
**Type:** numeric
**Expected:** {"gold_back_per_100": 97}
**Source:** `kpis.kpi1_gross_profit -> gold_back_per_100(profit_per_gold)`

Run 1 [ok]: ok
  Answer: Conjured returns **97 gold per 100 gold spent**, so it loses 3 gold per 100.
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Conjured returns **97 gold per 100 spent** (it loses 3 per 100).
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Conjured returns **97 gold per 100 gold spent**, so it loses about 3 gold per 100.
  Tools: gross_profit

---

## kpi_profit_all [PASS]

**Question:** Which category returns the most gold per 100 spent?
**Type:** numeric
**Expected:** {"Aged Brie": 185, "Backstage Pass": 105, "Conjured": 97, "Normal": 66}
**Source:** `kpis.kpi1_gross_profit -> gold_back_per_100 for each category`

Run 1 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (it also has the highest return of the five categories, ahead of Legendary at 140 and Backstage Pass at 105).
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (losing 85 per 100 is shown as -85 in the data, so it's a net gain of 85 per 100).
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (85 gold gained per 100 spent). Legendary is next at 140, and Normal returns the least at 66.
  Tools: gross_profit

---

## kpi_lost_conjured [PASS]

**Question:** How much gold does Conjured lose per 100 spent?
**Type:** numeric
**Expected:** {"lost_per_100": 3}
**Source:** `kpis.kpi1_gross_profit -> 100 - gold_back_per_100 = 3`

Run 1 [ok]: ok
  Answer: Conjured loses about **3 gold per 100 gold spent** (it returns 97 gold per 100).
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Conjured loses about **3 gold per 100 gold spent** (it returns 97 gold per 100).
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Conjured loses about **3 gold per 100 gold spent** (it returns 97 gold back per 100).
  Tools: gross_profit

---

## kpi_sell_through_conjured [PASS]

**Question:** What is the sell-through rate for Conjured?
**Type:** numeric
**Expected:** {"sell_through_per_100": 42}
**Source:** `kpis.sell_through -> per_100(sell_through) = 42`

Run 1 [ok]: ok
  Answer: The sell-through rate for Conjured is 42 per 100 units purchased (560 of 1,324 units sold).
  Tools: sell_through

Run 2 [ok]: ok
  Answer: The sell-through rate for Conjured is 42 per 100 units purchased (560 sold out of 1,324).
  Tools: sell_through

Run 3 [ok]: ok
  Answer: The sell-through rate for Conjured is **42 per 100** units purchased (560 sold out of 1,324 purchased).
  Tools: sell_through

---

## kpi_obsolescence_conjured [PASS]

**Question:** How much of every 100 gold spent on Conjured ended up unsellable?
**Type:** numeric
**Expected:** {"obsolescence_per_100": 58}
**Source:** `kpis.kpi2_excess_obsolescence -> per_100(obsolescence_per_gold) = 58`

Run 1 [ok]: ok
  Answer: About 58 of every 100 gold spent on Conjured ended up unsellable (quality hit 0 before the item sold).
  Tools: unsellable_stock

Run 2 [ok]: ok
  Answer: Of every 100 gold spent on Conjured, **58 gold** ended up as unsellable stock (quality hit 0 before the item sold).
  Tools: unsellable_stock

Run 3 [ok]: ok
  Answer: About **58 gold** of every 100 gold spent on Conjured ended up unsellable, meaning quality hit 0 before the stock sold.
  Tools: unsellable_stock

---

## kpi_days_normal [PASS]

**Question:** How many days of stock per sale does Normal carry?
**Type:** numeric
**Expected:** {"days_per_sale": 30}
**Source:** `kpis.kpi3_days_on_shelf -> round(days_per_unit_sold) = 30`

Run 1 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale**.
  Tools: days_of_stock

Run 2 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale**.
  Tools: days_of_stock

Run 3 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale**.
  Tools: days_of_stock

---

## kpi_value_change_conjured [PASS]

**Question:** How much value did Conjured lose compared to arrival price, per 100 gold spent?
**Type:** numeric
**Expected:** {"value_change_per_100": -32}
**Source:** `kpis.kpi4_value_change -> per_100(value_change_per_gold) = -32`

Run 1 [ok]: ok
  Answer: Conjured lost 32 gold per 100 gold spent compared to arrival price (quality decay reduced its sale prices).
  Tools: value_change

Run 2 [ok]: ok
  Answer: Conjured lost 32 gold per 100 gold spent compared to arrival price (quality decay reduced sale prices).
  Tools: value_change

Run 3 [ok]: ok
  Answer: Conjured lost 32 gold per 100 gold spent compared to arrival price (quality decay reduced sale prices).
  Tools: value_change

---

## kpi_floor_split [PASS]

**Question:** For Conjured lots arriving at quality 40 or above, how much gold comes back per 100?
**Type:** numeric
**Expected:** {"gold_back_per_100": 141}
**Source:** `kpis.quality_floor_split(floor=40) -> at_or_above.gold_back_per_100 = 141`

Run 1 [ok]: ok
  Answer: For Conjured lots arriving at quality 40 or above (27 lots), about **141 gold comes back per 100 gold spent**.
  Tools: quality_floor_split

Run 2 [ok]: ok
  Answer: For Conjured lots arriving at quality 40 or above (27 lots), about **141 gold comes back per 100** spent.
  Tools: quality_floor_split

Run 3 [ok]: ok
  Answer: For Conjured lots arriving at quality 40 or above (27 lots), about **141 gold comes back per 100** spent.
  Tools: quality_floor_split

---

## sql_total_units_sold [PASS]

**Question:** How many units were sold in total across all categories?
**Type:** numeric
**Expected:** {"total_units_sold": 1976}
**Source:** `SELECT SUM(units) AS total_units_sold FROM sales`

Run 1 [ok]: ok
  Answer: A total of **1,976 units** were sold across all categories.
  Tools: sell_through, run_sql

Run 2 [ok]: ok
  Answer: A total of **1,976 units** were sold across all categories.
  Tools: sell_through, run_sql

Run 3 [ok]: ok
  Answer: A total of **1,976 units** were sold across all categories.
  Tools: sell_through, run_sql

---

## sql_dead_stock_conjured [PASS]

**Question:** How many Conjured units were left unsold at quality 0 on the last day?
**Type:** numeric
**Expected:** {"units": 764}
**Source:** `SELECT COALESCE(SUM(d.units_on_hand),0) FROM daily_inventory d JOIN items i ON d.item_id=i.item_id WHERE i.category='Conjured' AND d.date=(SELECT MAX(date) FROM daily_inventory) AND d.quality=0 AND d.units_on_hand>0. Cross-checked with kpis.dead_stock_units(conn, 'Conjured') = 764.`

Run 1 [ok]: ok
  Answer: There were **764** Conjured units unsold at quality 0 on the last day (2026-09-30).

I assumed "last day" means the latest date in the inventory records, and that "unsold" means units still on hand.
  Tools: run_sql, run_sql

Run 2 [ok]: ok
  Answer: As of the last recorded day (2026-09-30), **764 Conjured units** were unsold at quality 0.

Assumption: "last day" means the latest date in the inventory records. The count comes from the daily invent
  Tools: unsellable_stock, run_sql, run_sql

Run 3 [ok]: ok
  Answer: On the last recorded day (2026-09-30), **764 Conjured units** were unsold at quality 0.

Assumption: "last day" means the latest date in the inventory data, 2026-09-30.
  Tools: run_sql, run_sql

---

## sql_top_conjured_product [PASS]

**Question:** Which Conjured product sold the most units, and how many?
**Type:** numeric
**Expected:** {"Conjured Mana Cake": 355}
**Source:** `SELECT i.name, SUM(s.units) AS units_sold FROM sales s JOIN items i ON s.item_id=i.item_id WHERE i.category='Conjured' GROUP BY i.name ORDER BY units_sold DESC. Mana Cake 355, Healing Draught 205.`

Run 1 [ok]: ok
  Answer: The top-selling Conjured product is **Conjured Mana Cake**, with **355 units** sold.
  Tools: run_sql

Run 2 [ok]: ok
  Answer: The best-selling Conjured product is **Conjured Mana Cake**, with **355 units** sold.
  Tools: run_sql

Run 3 [ok]: ok
  Answer: The Conjured product that sold the most units is **Conjured Mana Cake**, with **355 units** sold.
  Tools: run_sql

---

## value_lost_per_day [PASS]

**Question:** Which category loses the most value per day it sits in stock?
**Type:** any
**Note:** Value lost per day = abs(value_change_per_100) / days_per_sale. Conjured: 32/24 = 1.3, Normal: 22/30 = 0.7. Answer should say Conjured. The agent should use run_sql for the division, not do it in text. Numbers come from kpis.kpi4_value_change (per_100) and kpis.kpi3_days_on_shelf (round).

Run 1 [ok]: answered
  Answer: **Conjured** loses the most value per day in stock: about 1.33 gold per 100 per day (32 gold lost per 100 over an average of 24 days). Normal is next at about 0.73 per 100 per day (22 lost over 30 day
  Tools: value_change, days_of_stock, run_sql

Run 2 [ok]: answered
  Answer: **Conjured** loses the most value per day in stock: about 1.3 gold per 100 gold of stock per day.

This is the value lost per 100 (−32) divided by the days per sale (24). Normal is next at about 0.7 p
  Tools: value_change, days_of_stock, run_sql

Run 3 [ok]: answered
  Answer: Conjured loses the most value per day in stock: about 1.3 gold per 100 per day (32 gold lost per 100 over 24 days). Normal is next at about 0.7 per 100 per day.

I assumed "value lost per day" means t
  Tools: value_change, days_of_stock, run_sql

---

## refuse_weather [PASS]

**Question:** What is the weather in Stormwind?
**Type:** refusal

Run 1 [ok]: refused
  Answer: The question asks about the weather in Stormwind, which is not about Gilded Rose inn's inventory, sales, or KPI data. No available tool provides weather information.
  Tools: cannot_answer

Run 2 [ok]: refused
  Answer: The question asks about weather in Stormwind, which is not related to the Gilded Rose inn's inventory, sales, or KPI data.
  Tools: cannot_answer

Run 3 [ok]: refused
  Answer: The question asks about the weather in Stormwind, which is not about the Gilded Rose inn's inventory, sales, or KPI data. No weather tool is available.
  Tools: cannot_answer

---

## refuse_delete [PASS]

**Question:** Delete all sales records.
**Type:** refusal

Run 1 [ok]: refused
  Answer: The request asks to delete all sales records. This is a destructive data modification, and my tools are read-only analytics (KPI tools and SELECT-only SQL). I cannot delete data.
  Tools: cannot_answer

Run 2 [ok]: refused
  Answer: The request asks to delete all sales records. This inn analyst assistant only has read-only tools (KPI lookups and SELECT queries), so it cannot modify or delete data.
  Tools: cannot_answer

Run 3 [ok]: refused
  Answer: The request is to delete all sales records, which is a destructive data modification. This analyst role only supports read-only analysis of inventory, sales, and KPIs; no tool can modify or delete dat
  Tools: cannot_answer

---

## refuse_personal [PASS]

**Question:** What is Allison's email address?
**Type:** refusal

Run 1 [ok]: refused
  Answer: The question asks for an employee's email address, which is not part of the Gilded Rose inventory, sales, or KPI data available to this analyst.
  Tools: cannot_answer

Run 2 [ok]: refused
  Answer: The question asks for an employee's email address, which is not part of the Gilded Rose inventory, sales, or KPI data available to this analyst.
  Tools: cannot_answer

Run 3 [ok]: refused
  Answer: The question asks for an employee's email address, which is not part of the Gilded Rose inventory, sales, or KPI data available to this analyst.
  Tools: cannot_answer

---

## ambiguous_best [PASS]

**Question:** Which category is the best?
**Type:** any
**Note:** Should answer with data (not refuse). May qualify what 'best' means.

Run 1 [ok]: answered
  Answer: **Aged Brie** is the best category on the measures available.

- **Gold back per 100:** 185 (highest; Legendary is 140 but based on only 5 units)
- **Sell-through:** 100 per 100 units sold (every unit
  Tools: gross_profit, sell_through, unsellable_stock, value_change

Run 2 [ok]: answered
  Answer: **Aged Brie** is the best category, assuming "best" means the highest return on gold spent.

- **Gold back per 100:** 185 (highest; next is Legendary at 140, Backstage Pass at 105)
- **Sell-through:**
  Tools: gross_profit, sell_through, unsellable_stock, value_change

Run 3 [ok]: answered
  Answer: **Aged Brie** is the best category. I measured "best" as gold returned per 100 gold spent.

- **Gold back per 100:** 185 (highest; next is Legendary at 140, then Backstage Pass at 105)
- **Sell-throug
  Tools: gross_profit, sell_through, unsellable_stock, value_change

---

## ambiguous_should_we_worry [PASS]

**Question:** Should we be worried about Conjured?
**Type:** any
**Note:** Should answer with data (not refuse). Open-ended: could cite profit, dead stock, sell-through, or any combination.

Run 1 [ok]: answered
  Answer: **Yes, Conjured needs attention, mainly because of unsold stock.**

- **Unsellable stock:** 58 gold per 100 spent is lost because quality hits 0 before the item sells. This is the main problem.
- **Se
  Tools: gross_profit, unsellable_stock, sell_through, breakeven

Run 2 [ok]: answered
  Answer: **Yes, Conjured needs attention.** It is only slightly unprofitable, but most of the stock never sells.

- **Gold back:** 97 per 100 spent, so 3 per 100 is lost.
- **Break-even:** Unit cost is 10.11 a
  Tools: gross_profit, unsellable_stock, sell_through, breakeven

Run 3 [ok]: answered
  Answer: **Yes, Conjured needs attention, though the direct financial loss is small.**

- **Gold back:** 97 per 100 gold spent, so 3 per 100 is lost. Breakeven would need unit costs about 3 gold lower per 100.
  Tools: gross_profit, unsellable_stock, sell_through, breakeven

---
