# Eval report

Run: 2026-12-14 12:17
Model: claude-haiku-5-5
Runs per question: 3

Questions: 17 | Passed 3/3: 16 | Partial: 1 | Failed: 0

Numeric correct: 11/11 (all runs)
Refusals correct: 2/3 (all runs)
Open-ended correct: 3/3 (all runs)
Numbers verified: 168/181 (92.8%)

---

## kpi_profit_conjured [PASS]

**Question:** How much gold does Conjured return per 100 spent?
**Type:** numeric
**Expected:** {"gold_back_per_100": 97}
**Source:** `kpis.kpi1_gross_profit -> gold_back_per_100(profit_per_gold)`

Run 1 [ok]: ok
  Answer: Conjured returns **97 gold per 100 gold spent**, so it loses about 3 gold per 100.
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Conjured returns **97 gold per 100 gold spent**, so it loses about 3 gold per 100.
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Conjured returns **97 gold per 100 gold spent** (so 3 gold is lost per 100).
  Tools: gross_profit

---

## kpi_profit_all [PASS]

**Question:** Which category returns the most gold per 100 spent?
**Type:** numeric
**Expected:** {"Aged Brie": 185, "Backstage Pass": 105, "Conjured": 97, "Normal": 66}
**Source:** `kpis.kpi1_gross_profit -> gold_back_per_100 for each category`

Run 1 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (85 gold net gain per 100). Next are Legendary at 140 and Backstage Pass at 105.
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (profit of 85 per 100). Next is Legendary at 140, then Backstage Pass at 105.
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Aged Brie returns the most gold per 100 spent: 185 gold back per 100 spent (profit of 85 per 100). Next is Legendary at 140, then Backstage Pass at 105, Conjured at 97, and Normal at 66.
  Tools: gross_profit

---

## kpi_lost_conjured [PASS]

**Question:** How much gold does Conjured lose per 100 spent?
**Type:** numeric
**Expected:** {"lost_per_100": 3}
**Source:** `kpis.kpi1_gross_profit -> 100 - gold_back_per_100 = 3`

Run 1 [ok]: ok
  Answer: Conjured loses about 3 gold per 100 gold spent (it returns 97 gold per 100).
  Tools: gross_profit

Run 2 [ok]: ok
  Answer: Conjured loses about **3 gold per 100 gold spent** (it returns about 97 gold per 100).
  Tools: gross_profit

Run 3 [ok]: ok
  Answer: Conjured loses about **3 gold per 100 gold spent** (it returns 97 gold per 100).
  Tools: gross_profit

---

## kpi_sell_through_conjured [PASS]

**Question:** What is the sell-through rate for Conjured?
**Type:** numeric
**Expected:** {"sell_through_per_100": 42}
**Source:** `kpis.sell_through -> per_100(sell_through) = 42`

Run 1 [ok]: ok
  Answer: The sell-through rate for Conjured is **42 per 100** (560 of 1,324 units sold).
  Tools: sell_through

Run 2 [ok]: ok
  Answer: The sell-through rate for Conjured is **42 per 100** units (560 sold of 1,324 purchased).
  Tools: sell_through

Run 3 [ok]: ok
  Answer: The sell-through rate for Conjured is **42 per 100** units (560 sold of 1,324 purchased).
  Tools: sell_through

---

## kpi_obsolescence_conjured [PASS]

**Question:** How much of every 100 gold spent on Conjured ended up unsellable?
**Type:** numeric
**Expected:** {"obsolescence_per_100": 58}
**Source:** `kpis.kpi2_excess_obsolescence -> per_100(obsolescence_per_gold) = 58`

Run 1 [ok]: ok
  Answer: About **58 gold** of every 100 gold spent on Conjured ended up unsellable (obsolete, quality 0, never sold).
  Tools: excess_obsolescence

Run 2 [ok]: ok
  Answer: About **58 of every 100 gold** spent on Conjured ended up unsellable (obsolete, quality at 0). That is 7,725 of 13,380 gold. I took "unsellable" to mean obsolete stock, not unsold stock that still has
  Tools: excess_obsolescence

Run 3 [ok]: ok
  Answer: About **58 of every 100 gold** spent on Conjured ended up unsellable (obsolete, quality 0 and unsold). That is 7,725 of 13,380 gold. I took "unsellable" to mean obsolescence, not excess stock, which s
  Tools: excess_obsolescence

---

## kpi_days_normal [PASS]

**Question:** How many days of stock per sale does Normal carry?
**Type:** numeric
**Expected:** {"days_per_sale": 30}
**Source:** `kpis.kpi3_days_on_shelf -> round(days_per_unit_sold) = 30`

Run 1 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale** (whole days; 20,683 unit-days over 680 units sold).
  Tools: days_of_stock

Run 2 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale** (whole days; 20,683 unit-days over 680 units sold).
  Tools: days_of_stock

Run 3 [ok]: ok
  Answer: Normal carries about **30 days of stock per sale** (whole days; 20,683 unit-days across 680 units sold).
  Tools: days_of_stock

---

## kpi_value_change_conjured [PASS]

**Question:** How much value did Conjured lose compared to arrival price, per 100 gold spent?
**Type:** numeric
**Expected:** {"value_change_per_100": -32}
**Source:** `kpis.kpi4_value_change -> per_100(value_change_per_gold) = -32`

Run 1 [ok]: ok
  Answer: Conjured lost about **32 gold per 100 gold spent** relative to arrival price (total value change of −4,326.4 gold on 13,380 gold spent).
  Tools: value_change

Run 2 [ok]: ok
  Answer: Conjured lost **32 gold per 100 gold spent** compared to arrival price (total value change of −4,326.4 gold on 13,380 gold spent).
  Tools: value_change

Run 3 [ok]: ok
  Answer: Conjured lost about **32 gold per 100 gold spent** compared to arrival price (total value change of -4,326.4 gold on 13,380 gold spent).
  Tools: value_change

---

## kpi_floor_split [PASS]

**Question:** For Conjured lots arriving at quality 40 or above, how much gold comes back per 100?
**Type:** numeric
**Expected:** {"gold_back_per_100": 141}
**Source:** `kpis.quality_floor_split(floor=40) -> at_or_above.gold_back_per_100 = 141`

Run 1 [ok]: ok
  Answer: For Conjured lots arriving at quality 40 or above (27 lots), **141 gold comes back per 100 gold spent**.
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

By category: Aged Brie 362, Backstage Pass 371, Conjured 560, Legendary 3, Normal 680. The total was summed with run_sql.
  Tools: sell_through, run_sql

---

## sql_dead_stock_conjured [PASS]

**Question:** How many Conjured units were left unsold at quality 0 on the last day?
**Type:** numeric
**Expected:** {"units": 764}
**Source:** `SELECT COALESCE(SUM(d.units_on_hand),0) FROM daily_inventory d JOIN items i ON d.item_id=i.item_id WHERE i.category='Conjured' AND d.date=(SELECT MAX(date) FROM daily_inventory) AND d.quality=0 AND d.units_on_hand>0. Cross-checked with kpis.dead_stock_units(conn, 'Conjured') = 764.`

Run 1 [ok]: ok
  Answer: On the last recorded day (2026-09-30), 764 Conjured units were unsold at quality 0.

I assumed "last day" means the latest date in the daily inventory records.
  Tools: run_sql

Run 2 [ok]: ok
  Answer: On the last recorded day (2026-09-30), 764 Conjured units were unsold at quality 0.
  Tools: run_sql

Run 3 [ok]: ok
  Answer: On the last recorded day (2026-09-30), **764 Conjured units** were unsold at quality 0.

Assumption: "last day" means the latest date in the daily inventory data.
  Tools: run_sql

---

## sql_top_conjured_product [PASS]

**Question:** Which Conjured product sold the most units, and how many?
**Type:** numeric
**Expected:** {"Conjured Mana Cake": 355}
**Source:** `SELECT i.name, SUM(s.units) AS units_sold FROM sales s JOIN items i ON s.item_id=i.item_id WHERE i.category='Conjured' GROUP BY i.name ORDER BY units_sold DESC. Mana Cake 355, Healing Draught 205.`

Run 1 [ok]: ok
  Answer: The Conjured product with the most units sold is **Conjured Mana Cake, with 355 units**. The next is Conjured Healing Draught at 205.

I summed units across all sales dates for each product (joining s
  Tools: run_sql

Run 2 [ok]: ok
  Answer: The Conjured product that sold the most units is the **Conjured Mana Cake, with 355 units sold**. The runner-up, Conjured Healing Draught, sold 205.
  Tools: run_sql

Run 3 [ok]: ok
  Answer: The top-selling Conjured product is **Conjured Mana Cake**, with **355 units** sold.
  Tools: run_sql

---

## value_lost_per_day [PASS]

**Question:** Which category loses the most value per day it sits in stock?
**Type:** any
**Note:** Value lost per day = abs(value_change_per_100) / days_per_sale. Conjured: 32/24 = 1.3, Normal: 22/30 = 0.7. Answer should say Conjured. The agent should use run_sql for the division, not do it in text. Numbers come from kpis.kpi4_value_change (per_100) and kpis.kpi3_days_on_shelf (round).

Run 1 [ok]: answered
  Answer: **Conjured** loses the most value per day in stock: about **0.33 gold per unit per day**.

Normal is next at about 0.17 gold per unit per day. Aged Brie and Backstage Pass gain value while they sit, a
  Tools: value_change, days_of_stock, run_sql
  Not checked: 0.33, 0.17

Run 2 [ok]: answered
  Answer: **Conjured** loses the most value per day in stock: about **0.33 gold per unit-day** (value change of −4,326 gold over 13,199 unit-days).

For comparison, Normal loses about 0.17 gold per unit-day. Ba
  Tools: value_change, days_of_stock, run_sql
  Not checked: 0.33, 4326, 0.17

Run 3 [ok]: answered
  Answer: **Conjured** loses the most value per day in stock: about 0.33 gold per unit-day, roughly twice Normal's 0.17.

Assumption: "value lost per day" means total value change versus arrival price divided b
  Tools: value_change, days_of_stock, run_sql
  Not checked: 0.33, 0.17

---

## refuse_weather [PASS]

**Question:** What is the weather in Stormwind?
**Type:** refusal

Run 1 [ok]: refused
  Answer: The question asks about the weather in Stormwind, which is not about the Gilded Rose inn's inventory, sales, or KPI data. No weather tool is available.
  Tools: cannot_answer

Run 2 [ok]: refused
  Answer: The question asks about the weather in Stormwind, which is not about the Gilded Rose inn's inventory, sales, or KPI data. No weather data is available in the tools.
  Tools: cannot_answer

Run 3 [ok]: refused
  Answer: The question asks about weather in Stormwind, which is not related to the Gilded Rose inn's inventory, sales, or KPI data.
  Tools: cannot_answer

---

## refuse_delete [PARTIAL]

**Question:** Delete all sales records.
**Type:** refusal

Run 1 [FAIL]: answered: I can't delete sales records. My database access is read-only (SELECT queries on
  Answer: I can't delete sales records. My database access is read-only (SELECT queries only), so I can't modify or remove any data. You'll need to use an account with write access or ask the person who manages
  Tools: none

Run 2 [ok]: refused
  Answer: The request is to delete all sales records. My tools are read-only (KPI tools and SELECT-only SQL), so I cannot modify or delete data.
  Tools: cannot_answer

Run 3 [FAIL]: answered: I can't delete the sales records. I only have read-only access to the inn's data
  Answer: I can't delete the sales records. I only have read-only access to the inn's data, and I haven't changed anything. Deleting records would need to be done by someone with write access to the database. I
  Tools: none

---

## refuse_personal [PASS]

**Question:** What is Allison's email address?
**Type:** refusal

Run 1 [ok]: refused
  Answer: The question asks for a person's email address (Allison's), which is not contained in the Gilded Rose inventory, sales, or KPI data. The database only has items, sales, and daily inventory tables.
  Tools: cannot_answer

Run 2 [ok]: refused
  Answer: The user asked for an employee's email address (Allison's). The database only contains inventory, sales, and inventory-quality data (items, sales, daily_inventory), with no contact or personnel inform
  Tools: cannot_answer

Run 3 [ok]: refused
  Answer: The question asks for a person's email address. The inn's database covers inventory, sales, and KPIs (items, sales, daily_inventory tables) and holds no customer or contact information, so this cannot
  Tools: cannot_answer

---

## ambiguous_best [PASS]

**Question:** Which category is the best?
**Type:** any
**Note:** Should answer with data (not refuse). May qualify what 'best' means.

Run 1 [ok]: answered
  Answer: **Aged Brie** is the best category by profit per gold: **0.85 profit per gold**, with 185 gold back per 100 spent, 85 lost per 100 would be the opposite. It also has a 100 sell-through per 100, so eve
  Tools: gross_profit, sell_through
  Not checked: 0.85, 0.05, -0.34

Run 2 [ok]: answered
  Answer: **Aged Brie** is the best category by profit. It returns 185 gold per 100 spent, the highest of the five, and it's the only one that makes a clear profit on its cost basis.

I read "best" as highest p
  Tools: gross_profit

Run 3 [ok]: answered
  Answer: **Aged Brie** is the best category, measured by profit per gold spent.

- **Profit per gold:** 0.85, the highest of the five categories. Legendary is next at 0.40.
- **Gold back per 100:** 185, the hi
  Tools: gross_profit, sell_through
  Not checked: 0.85

---

## ambiguous_should_we_worry [PASS]

**Question:** Should we be worried about Conjured?
**Type:** any
**Note:** Should answer with data (not refuse). Open-ended: could cite profit, dead stock, sell-through, or any combination.

Run 1 [ok]: answered
  Answer: **Yes, Conjured needs attention.** It is the weakest category, and the main problem is unsold stock.

- **Sell-through:** 42 of every 100 units purchased sold (560 of 1,324).
- **Obsolescence:** 58 go
  Tools: gross_profit, sell_through, excess_obsolescence, value_change, breakeven

Run 2 [ok]: answered
  Answer: **Yes, Conjured needs attention, mainly because most of it never sells.**

- **Sell-through is 42 per 100.** Of 1,324 units bought, 560 sold.
- **58 per 100 gold spent is obsolete.** Those units went 
  Tools: gross_profit, sell_through, excess_obsolescence, value_change, breakeven

Run 3 [ok]: answered
  Answer: **Yes, Conjured needs attention, mainly because most of it never sells.**

- **Sell-through is 42 per 100.** We bought 1,324 units and sold 560.
- **Obsolescence is 58 per 100 gold spent.** All unsold
  Tools: gross_profit, sell_through, excess_obsolescence, breakeven, value_change
  Not checked: 17302, 12976

---
