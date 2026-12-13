#!/usr/bin/env python3
"""Profile data quality in a dataset directory.

Usage: python tools/profile_data.py [folder]
Default folder: data/

Output: one row per rule showing violation count and one example.
Rows marked with * have at least one violation.
"""

import sys
from pathlib import Path
import duckdb

CANONICAL_CATEGORIES = ("Normal", "Aged Brie", "Legendary", "Backstage Pass", "Conjured")
EXAMPLE_MAX = 90  # truncate long example strings in the table

# Plain-English description and cleaning action for each rule.
# Used by the dashboard (trust tab) to show the issues table.
RULE_INFO = {
    "items: no duplicate item_id":
        ("Duplicate items in the catalog", "Removed duplicates"),
    "items: category is canonical":
        ("Misspelled category names", "Corrected spelling"),
    "items: units_purchased >= 1":
        ("Items with zero or negative units purchased", "Flagged for review"),
    "items: initial_quality in [0,50] for non-Legendary":
        ("Quality above 50 on non-Legendary items", "Recovered from the unit price"),
    "items: initial_quality = 80 for Legendary":
        ("Legendary item quality was not 80", "Set to 80"),
    "items: base_price > 0":
        ("Items with zero or negative base price", "Flagged for review"),
    "items: unit_cost > 0":
        ("Items with zero or negative unit cost", "Flagged for review"),
    "items: unit_cost < base_price":
        ("Unit cost higher than base price", "Flagged for review"),
    "inv: no duplicate (item_id, date)":
        ("Duplicate daily inventory rows", "Removed duplicates"),
    "inv: item_id exists in items":
        ("Inventory rows for unknown items", "Removed orphan rows"),
    "inv: each item appears on every date present in the file":
        ("Items missing on some dates", "No action needed"),
    "inv: no gap in date sequence":
        ("Missing dates in the feed (18 September outage)",
         "Left out: recovery would mean guessing"),
    "inv: quality in [0,50] for non-Legendary":
        ("Daily quality above 50 on non-Legendary items",
         "Recovered from the unit price"),
    "inv: quality = 80 for Legendary":
        ("Legendary daily quality was not 80", "Set to 80"),
    "inv: quality is not null":
        ("Missing quality values", "Recovered from the unit price"),
    "inv: sell_in is not null":
        ("Missing sell-in values", "Recovered from previous day"),
    "inv: unit_price is not null":
        ("Missing unit prices", "Recalculated from quality and base price"),
    "inv: units_on_hand >= 0":
        ("Negative stock counts",
         "Recalculated from previous day minus sales"),
    "inv: unit_price = round(base_price*quality/50,2) for non-Legendary":
        ("Unit price does not match quality formula",
         "Quality was wrong, recovered from the price"),
    "inv: unit_price = base_price for Legendary":
        ("Legendary price does not match base price", "Set to base price"),
    "inv: category is canonical":
        ("Misspelled category in daily inventory",
         "Corrected from items table"),
    "inv: quality=0 items have no sales that day":
        ("Sales recorded on days when quality was zero",
         "Flagged for review"),
    "inv: units_on_hand = prev_day_on_hand - units_sold (consecutive days only)":
        ("Stock count does not match previous day minus sales",
         "Resolved by fixing duplicates and negative stock"),
    "sales: no duplicate sale_id":
        ("Duplicate sale row", "Removed duplicate"),
    "sales: item_id exists in items":
        ("Sales for unknown items", "Removed orphan rows"),
    "sales: units >= 1":
        ("Sales with zero or negative units", "Flagged for review"),
    "sales: revenue = round(units * unit_price, 2)":
        ("Revenue does not match units times price", "Recalculated"),
}


def run_checks(folder: Path) -> list[tuple[str, int, str]]:
    """Run all checks. Return list of (rule_name, violation_count, example)."""
    con = duckdb.connect()

    items_path = str(folder / "items.csv")
    inv_path   = str(folder / "daily_inventory.csv")
    sales_path = str(folder / "sales.csv")

    con.execute(f"CREATE VIEW items     AS SELECT * FROM read_csv_auto('{items_path}')")
    con.execute(f"CREATE VIEW inventory AS SELECT * FROM read_csv_auto('{inv_path}')")
    con.execute(f"CREATE VIEW sales     AS SELECT * FROM read_csv_auto('{sales_path}')")

    cats = ", ".join(f"'{c}'" for c in CANONICAL_CATEGORIES)

    # Each entry: (rule_name, sql_that_returns_violating_rows)
    checks = [
        # ---- items.csv ----
        (
            "items: no duplicate item_id",
            "SELECT item_id, COUNT(*) AS n FROM items GROUP BY item_id HAVING n > 1",
        ),
        (
            "items: category is canonical",
            f"SELECT item_id, category FROM items WHERE category NOT IN ({cats})",
        ),
        (
            "items: units_purchased >= 1",
            "SELECT item_id, units_purchased FROM items WHERE units_purchased < 1",
        ),
        (
            "items: initial_quality in [0,50] for non-Legendary",
            """SELECT item_id, category, initial_quality FROM items
               WHERE category != 'Legendary'
                 AND (initial_quality < 0 OR initial_quality > 50)""",
        ),
        (
            "items: initial_quality = 80 for Legendary",
            """SELECT item_id, initial_quality FROM items
               WHERE category = 'Legendary' AND initial_quality != 80""",
        ),
        (
            "items: base_price > 0",
            "SELECT item_id, base_price FROM items WHERE base_price <= 0",
        ),
        (
            "items: unit_cost > 0",
            "SELECT item_id, unit_cost FROM items WHERE unit_cost <= 0",
        ),
        (
            "items: unit_cost < base_price",
            "SELECT item_id, unit_cost, base_price FROM items WHERE unit_cost >= base_price",
        ),

        # ---- daily_inventory.csv ----
        (
            "inv: no duplicate (item_id, date)",
            """SELECT item_id, date, COUNT(*) AS n
               FROM inventory GROUP BY item_id, date HAVING n > 1""",
        ),
        (
            "inv: item_id exists in items",
            """SELECT DISTINCT inv.item_id FROM inventory inv
               LEFT JOIN items t ON inv.item_id = t.item_id
               WHERE t.item_id IS NULL""",
        ),
        (
            "inv: each item appears on every date present in the file",
            """WITH all_combos AS (
                   SELECT i.item_id, d.date
                   FROM items i
                   CROSS JOIN (SELECT DISTINCT date FROM inventory) d
               )
               SELECT c.item_id, c.date
               FROM all_combos c
               LEFT JOIN inventory inv ON c.item_id = inv.item_id AND c.date = inv.date
               WHERE inv.item_id IS NULL""",
        ),
        (
            "inv: no gap in date sequence",
            """WITH ordered AS (
                   SELECT DISTINCT date,
                          LAG(date) OVER (ORDER BY date) AS prev_date
                   FROM inventory
               )
               SELECT date, prev_date,
                      datediff('day', prev_date, date) AS gap_days
               FROM ordered
               WHERE prev_date IS NOT NULL
                 AND datediff('day', prev_date, date) > 1""",
        ),
        (
            "inv: quality in [0,50] for non-Legendary",
            """SELECT inv.item_id, inv.date, inv.quality
               FROM inventory inv
               JOIN items t ON inv.item_id = t.item_id
               WHERE t.category != 'Legendary'
                 AND (inv.quality < 0 OR inv.quality > 50)""",
        ),
        (
            "inv: quality = 80 for Legendary",
            """SELECT inv.item_id, inv.date, inv.quality
               FROM inventory inv
               JOIN items t ON inv.item_id = t.item_id
               WHERE t.category = 'Legendary' AND inv.quality != 80""",
        ),
        (
            "inv: quality is not null",
            "SELECT item_id, date FROM inventory WHERE quality IS NULL",
        ),
        (
            "inv: sell_in is not null",
            "SELECT item_id, date FROM inventory WHERE sell_in IS NULL",
        ),
        (
            "inv: unit_price is not null",
            "SELECT item_id, date FROM inventory WHERE unit_price IS NULL",
        ),
        (
            "inv: units_on_hand >= 0",
            "SELECT item_id, date, units_on_hand FROM inventory WHERE units_on_hand < 0",
        ),
        (
            "inv: unit_price = round(base_price*quality/50,2) for non-Legendary",
            """SELECT inv.item_id, inv.date, inv.unit_price,
                      ROUND(t.base_price * inv.quality / 50.0, 2) AS expected
               FROM inventory inv
               JOIN items t ON inv.item_id = t.item_id
               WHERE t.category != 'Legendary'
                 AND ABS(inv.unit_price - ROUND(t.base_price * inv.quality / 50.0, 2)) > 0.01""",
        ),
        (
            "inv: unit_price = base_price for Legendary",
            """SELECT inv.item_id, inv.date, inv.unit_price, t.base_price
               FROM inventory inv
               JOIN items t ON inv.item_id = t.item_id
               WHERE t.category = 'Legendary'
                 AND ABS(inv.unit_price - t.base_price) > 0.01""",
        ),
        (
            "inv: category is canonical",
            f"SELECT item_id, date, category FROM inventory WHERE category NOT IN ({cats})",
        ),
        (
            "inv: quality=0 items have no sales that day",
            """SELECT inv.item_id, inv.date, inv.quality, s.units
               FROM inventory inv
               JOIN sales s ON inv.item_id = s.item_id AND inv.date = s.date
               WHERE inv.quality = 0""",
        ),
        (
            "inv: units_on_hand = prev_day_on_hand - units_sold (consecutive days only)",
            """WITH daily_sold AS (
                   SELECT item_id, date, SUM(units) AS units_sold
                   FROM sales GROUP BY item_id, date
               ),
               lagged AS (
                   SELECT inv.item_id, inv.date, inv.units_on_hand,
                          LAG(inv.units_on_hand) OVER (PARTITION BY inv.item_id ORDER BY inv.date) AS prev_on_hand,
                          LAG(inv.date)          OVER (PARTITION BY inv.item_id ORDER BY inv.date) AS prev_date,
                          COALESCE(ds.units_sold, 0) AS units_sold
                   FROM inventory inv
                   LEFT JOIN daily_sold ds ON inv.item_id = ds.item_id AND inv.date = ds.date
               )
               SELECT item_id, date, prev_on_hand, units_sold, units_on_hand,
                      (prev_on_hand - units_sold) AS expected_on_hand
               FROM lagged
               WHERE prev_on_hand IS NOT NULL
                 AND datediff('day', prev_date, date) = 1
                 AND units_on_hand != (prev_on_hand - units_sold)""",
        ),

        # ---- sales.csv ----
        (
            "sales: no duplicate sale_id",
            "SELECT sale_id, COUNT(*) AS n FROM sales GROUP BY sale_id HAVING n > 1",
        ),
        (
            "sales: item_id exists in items",
            """SELECT DISTINCT s.item_id FROM sales s
               LEFT JOIN items t ON s.item_id = t.item_id
               WHERE t.item_id IS NULL""",
        ),
        (
            "sales: units >= 1",
            "SELECT sale_id, item_id, units FROM sales WHERE units < 1",
        ),
        (
            "sales: revenue = round(units * unit_price, 2)",
            """SELECT sale_id, units, unit_price, revenue,
                      ROUND(units * unit_price, 2) AS expected
               FROM sales
               WHERE ABS(revenue - ROUND(units * unit_price, 2)) > 0.01""",
        ),
    ]

    results = []
    for rule_name, query in checks:
        rel = con.execute(query)
        col_names = [desc[0] for desc in rel.description]
        rows = rel.fetchall()
        count = len(rows)
        if count > 0:
            first = rows[0]
            example = ", ".join(f"{col_names[i]}={first[i]}" for i in range(len(col_names)))
            if len(example) > EXAMPLE_MAX:
                example = example[:EXAMPLE_MAX - 3] + "..."
        else:
            example = "-"
        results.append((rule_name, count, example))

    return results


def print_table(results: list[tuple[str, int, str]]) -> None:
    col1 = max(len(r[0]) for r in results)
    col3 = max(len(r[2]) for r in results)
    hdr_violations = "violations"
    col2 = len(hdr_violations)

    sep = f"+{'-' * (col1 + 2)}+{'-' * (col2 + 2)}+{'-' * (col3 + 2)}+"
    print(sep)
    print(f"| {'rule':<{col1}} | {hdr_violations:>{col2}} | {'example':<{col3}} |")
    print(sep)
    for rule, count, example in results:
        marker = " *" if count > 0 else "  "
        print(f"| {rule + marker:<{col1}} | {count:>{col2}} | {example:<{col3}} |")
    print(sep)
    total = sum(r[1] for r in results)
    failing = sum(1 for r in results if r[1] > 0)
    print(f"\n{failing} rules violated, {total} total violating rows")


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
    if not folder.exists():
        print(f"folder not found: {folder}", file=sys.stderr)
        sys.exit(1)
    print(f"Profiling: {folder}/\n")
    results = run_checks(folder)
    print_table(results)


if __name__ == "__main__":
    main()
