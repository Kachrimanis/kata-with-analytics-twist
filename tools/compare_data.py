#!/usr/bin/env python3
"""Compare two dataset directories: items, daily_inventory, and sales.

Usage:
    python tools/compare_data.py LEFT RIGHT [--left LABEL] [--right LABEL]

Keys used for joining:
    items.csv            item_id
    daily_inventory.csv  (item_id, date)
    sales.csv            (item_id, date)

For each table: matched rows, differing rows, and rows present on one side only.
When there are differences: column breakdown and category breakdown.
"""

import argparse
from pathlib import Path
import duckdb

FLOAT_TOL = 0.01  # tolerance for unit_price / revenue comparisons


def _n(con, sql):
    return con.execute(sql).fetchone()[0]


def compare_table(con, label, key_cols, str_cols, int_cols, flt_cols, lv, rv):
    """Print a comparison block for one CSV table."""
    key_join = " AND ".join(f"l.{c} = r.{c}" for c in key_cols)

    exact_parts = [f"l.{c} IS DISTINCT FROM r.{c}" for c in str_cols + int_cols]
    float_parts = [f"ABS(COALESCE(l.{c}, 0) - COALESCE(r.{c}, 0)) > {FLOAT_TOL}" for c in flt_cols]
    diff_cond = " OR ".join(exact_parts + float_parts)

    matched   = _n(con, f"SELECT COUNT(*) FROM {lv} l JOIN {rv} r ON {key_join} WHERE NOT ({diff_cond})")
    differing = _n(con, f"SELECT COUNT(*) FROM {lv} l JOIN {rv} r ON {key_join} WHERE {diff_cond}")
    left_only = _n(con, f"SELECT COUNT(*) FROM {lv} l LEFT JOIN {rv} r ON {key_join} WHERE r.{key_cols[0]} IS NULL")
    right_only = _n(con, f"SELECT COUNT(*) FROM {rv} r LEFT JOIN {lv} l ON {key_join} WHERE l.{key_cols[0]} IS NULL")

    print(f"\n{label}  (key: {', '.join(key_cols)})")
    print(f"  matched {matched:>6}  differing {differing:>5}  left-only {left_only:>5}  right-only {right_only:>5}")

    # One-sided rows: date list (compact) and category breakdown
    if left_only > 0:
        _show_one_sided(con, "left-only", key_cols, key_join, lv, rv, side="left")
    if right_only > 0:
        _show_one_sided(con, "right-only", key_cols, key_join, lv, rv, side="right")

    # Column and category breakdown for differing rows
    if differing > 0:
        print("  columns with differences:")
        for c in str_cols + int_cols:
            n = _n(con, f"SELECT COUNT(*) FROM {lv} l JOIN {rv} r ON {key_join} WHERE l.{c} IS DISTINCT FROM r.{c}")
            if n > 0:
                print(f"    {c:<20} {n:>6}")
        for c in flt_cols:
            n = _n(con, f"SELECT COUNT(*) FROM {lv} l JOIN {rv} r ON {key_join} WHERE ABS(COALESCE(l.{c},0) - COALESCE(r.{c},0)) > {FLOAT_TOL}")
            if n > 0:
                print(f"    {c:<20} {n:>6}")

        _show_by_category(con, "differing rows by category", key_join, diff_cond, lv, rv)


def _show_one_sided(con, label, key_cols, key_join, lv, rv, side):
    """Show one-sided rows: distinct dates (if present) and counts by category."""
    # Distinct dates if the key includes date
    if "date" in key_cols:
        if side == "left":
            sql = f"SELECT DISTINCT l.date FROM {lv} l LEFT JOIN {rv} r ON {key_join} WHERE r.{key_cols[0]} IS NULL ORDER BY l.date"
        else:
            sql = f"SELECT DISTINCT r.date FROM {rv} r LEFT JOIN {lv} l ON {key_join} WHERE l.{key_cols[0]} IS NULL ORDER BY r.date"
        dates = [str(d[0]) for d in con.execute(sql).fetchall()]
        if len(dates) <= 5:
            print(f"  {label} dates: {', '.join(dates)}")
        else:
            print(f"  {label} dates: {', '.join(dates[:3])} ... {dates[-1]} ({len(dates)} dates total)")

    # Category breakdown for one-sided rows
    if side == "left":
        cat_sql = f"""
            SELECT i.category, COUNT(*) n
            FROM {lv} l LEFT JOIN {rv} r ON {key_join}
            JOIN l_items i ON l.item_id = i.item_id
            WHERE r.{key_cols[0]} IS NULL
            GROUP BY i.category ORDER BY n DESC
        """
    else:
        cat_sql = f"""
            SELECT i.category, COUNT(*) n
            FROM {rv} r LEFT JOIN {lv} l ON {key_join}
            JOIN l_items i ON r.item_id = i.item_id
            WHERE l.{key_cols[0]} IS NULL
            GROUP BY i.category ORDER BY n DESC
        """
    rows = con.execute(cat_sql).fetchall()
    if rows and not (len(rows) == 1 and rows[0][1] == 0):
        print(f"  {label} by category:")
        for cat, n in rows:
            print(f"    {str(cat):<20} {n:>6}")


def _show_by_category(con, label, key_join, diff_cond, lv, rv):
    rows = con.execute(f"""
        SELECT i.category, COUNT(*) n
        FROM {lv} l JOIN {rv} r ON {key_join}
        JOIN l_items i ON l.item_id = i.item_id
        WHERE {diff_cond}
        GROUP BY i.category ORDER BY n DESC
    """).fetchall()
    if rows:
        print(f"  {label}:")
        for cat, n in rows:
            print(f"    {str(cat):<20} {n:>6}")


def compare_summary(left: Path, right: Path) -> dict:
    """Return structured comparison results for the dashboard.

    Compares two dataset directories table by table.
    Returns counts of matched, differing, and one-sided rows,
    plus a category breakdown of inventory differences.
    """
    con = duckdb.connect()
    for pfx, folder in [("l", left), ("r", right)]:
        for tbl in ["items", "daily_inventory", "sales"]:
            con.execute(
                f"CREATE VIEW {pfx}_{tbl} AS "
                f"SELECT * FROM read_csv_auto('{folder / (tbl + '.csv')}')"
            )

    diff_cond = (
        "l.quality != r.quality OR ABS(l.unit_price - r.unit_price) > 0.01"
        " OR l.sell_in != r.sell_in OR l.units_on_hand != r.units_on_hand"
    )
    match_cond = (
        "l.quality = r.quality AND ABS(l.unit_price - r.unit_price) <= 0.01"
        " AND l.sell_in = r.sell_in AND l.units_on_hand = r.units_on_hand"
    )
    join_on = "l.item_id = r.item_id AND l.date = r.date"

    inv_matched = _n(con,
        f"SELECT COUNT(*) FROM l_daily_inventory l"
        f" JOIN r_daily_inventory r ON {join_on} WHERE {match_cond}")
    inv_differing = _n(con,
        f"SELECT COUNT(*) FROM l_daily_inventory l"
        f" JOIN r_daily_inventory r ON {join_on} WHERE {diff_cond}")
    inv_cats = con.execute(
        f"SELECT i.category, COUNT(*) AS n"
        f" FROM l_daily_inventory l"
        f" JOIN r_daily_inventory r ON {join_on}"
        f" JOIN l_items i ON l.item_id = i.item_id"
        f" WHERE {diff_cond}"
        f" GROUP BY i.category ORDER BY n DESC"
    ).fetchall()

    sales_join = "l.item_id = r.item_id AND l.date = r.date"
    sales_legacy_only = _n(con,
        f"SELECT COUNT(*) FROM l_sales l"
        f" LEFT JOIN r_sales r ON {sales_join} WHERE r.item_id IS NULL")
    sales_corrected_only = _n(con,
        f"SELECT COUNT(*) FROM r_sales r"
        f" LEFT JOIN l_sales l ON {sales_join} WHERE l.item_id IS NULL")
    sales_diff = _n(con,
        f"SELECT COUNT(*) FROM l_sales l"
        f" JOIN r_sales r ON {sales_join}"
        f" WHERE l.units != r.units"
        f" OR ABS(l.unit_price - r.unit_price) > {FLOAT_TOL}"
        f" OR ABS(l.revenue - r.revenue) > {FLOAT_TOL}")

    inv_left_only = _n(con,
        f"SELECT COUNT(*) FROM l_daily_inventory l"
        f" LEFT JOIN r_daily_inventory r ON {join_on} WHERE r.item_id IS NULL")
    inv_right_only = _n(con,
        f"SELECT COUNT(*) FROM r_daily_inventory r"
        f" LEFT JOIN l_daily_inventory l ON {join_on} WHERE l.item_id IS NULL")
    right_dates = []
    if inv_right_only > 0:
        right_dates = [str(d[0]) for d in con.execute(
            f"SELECT DISTINCT r.date FROM r_daily_inventory r"
            f" LEFT JOIN l_daily_inventory l ON {join_on}"
            f" WHERE l.item_id IS NULL ORDER BY r.date"
        ).fetchall()]

    return {
        "inventory_matched": inv_matched,
        "inventory_differing": inv_differing,
        "inventory_categories": [(c, n) for c, n in inv_cats],
        "inventory_left_only": inv_left_only,
        "inventory_right_only": inv_right_only,
        "inventory_right_only_dates": right_dates,
        "sales_legacy_only": sales_legacy_only,
        "sales_corrected_only": sales_corrected_only,
        "sales_value_diff": sales_diff,
    }


def compare(left: Path, right: Path, label_l: str, label_r: str) -> None:
    con = duckdb.connect()

    for pfx, folder in [("l", left), ("r", right)]:
        for tbl in ["items", "daily_inventory", "sales"]:
            con.execute(f"CREATE VIEW {pfx}_{tbl} AS SELECT * FROM read_csv_auto('{folder / (tbl + '.csv')}')")

    print(f"\n{'=' * 60}")
    print(f"Comparison: {label_l}  vs  {label_r}")
    print(f"{'=' * 60}")

    compare_table(con, "items.csv", ["item_id"],
                  str_cols=["name", "category", "supplier", "purchase_date"],
                  int_cols=["units_purchased", "initial_sell_in", "initial_quality"],
                  flt_cols=["unit_cost", "base_price", "daily_demand"],
                  lv="l_items", rv="r_items")

    compare_table(con, "daily_inventory.csv", ["item_id", "date"],
                  str_cols=["name", "category"],
                  int_cols=["sell_in", "quality", "units_on_hand"],
                  flt_cols=["unit_price"],
                  lv="l_daily_inventory", rv="r_daily_inventory")

    compare_table(con, "sales.csv", ["item_id", "date"],
                  str_cols=[],
                  int_cols=["units"],
                  flt_cols=["unit_price", "revenue"],
                  lv="l_sales", rv="r_sales")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("left")
    ap.add_argument("right")
    ap.add_argument("--left", dest="label_l", default=None)
    ap.add_argument("--right", dest="label_r", default=None)
    args = ap.parse_args()
    compare(Path(args.left), Path(args.right),
            args.label_l or args.left,
            args.label_r or args.right)


if __name__ == "__main__":
    main()
