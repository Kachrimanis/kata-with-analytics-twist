#!/usr/bin/env python3
"""Clean a dataset directory and write the result to a new directory.

Usage: python tools/clean_data.py [--src SRC] [--out OUT]
Default src: data/
Default out: data_cleaned/

Assumptions
-----------
A1  When quality and unit_price disagree for a non-Legendary item,
    unit_price is correct. The quality it implies
    (round(unit_price * 50 / base_price)) is always a whole number in [0, 50].
A2  Stock changes only through sales - no restocking or returns during the
    month. This holds on every row not affected by the negative-stock noise.

Decisions applied (in this order)
-----------------------------------
1. dedup_inventory      Remove duplicate (item_id, date) rows; keep first.
2. dedup_sales          Remove duplicate sale_id rows; keep first.
3. category_from_items  Copy category from items.csv (had no issues in profiling).
4. quality_from_price   quality > 50 or null: round(unit_price * 50 / base_price).
5. legendary_quality    Legendary quality != 80: set to 80.
6. unit_price_from_quality  null unit_price: round(base_price * quality / 50, 2);
                            Legendary = base_price.
7. sell_in_from_prev    null sell_in: first day -> initial_sell_in from items.csv;
                        later days -> prev_sell_in - 1 (Legendary: unchanged).
8. stock_from_prev      units_on_hand < 0: prev_on_hand - units_sold (A2).

Sep 18 is not filled in; the date gap remains in data_cleaned/.

Every change is recorded in data_cleaned/changes.csv.
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _int(v):
    s = str(v).strip() if v is not None else ""
    return int(float(s)) if s else None


def _float(v):
    s = str(v).strip() if v is not None else ""
    return float(s) if s else None


def _fmti(v):
    return "" if v is None else str(int(v))


def _fmtf(v):
    return "" if v is None else f"{v:.2f}"


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def clean(src: Path, out: Path) -> None:
    changes: list[dict] = []

    def rec(item_id, date, col, old, new, rule):
        changes.append({
            "item_id":   item_id,
            "date":      str(date),
            "column":    col,
            "old_value": "" if old is None else str(old),
            "new_value": "" if new is None else str(new),
            "rule":      rule,
        })

    # ---- load ----
    items_raw  = _read(src / "items.csv")
    inv_raw    = _read(src / "daily_inventory.csv")
    sales_raw  = _read(src / "sales.csv")

    # items: parse numeric fields; no issues found, used only as reference
    items: dict[str, dict] = {}
    for r in items_raw:
        items[r["item_id"]] = {
            **r,
            "base_price":      float(r["base_price"]),
            "initial_sell_in": int(r["initial_sell_in"]),
            "units_purchased": int(r["units_purchased"]),
        }

    # inventory: parse typed fields (empty string -> None)
    inv = [
        {
            "date":          r["date"],
            "item_id":       r["item_id"],
            "name":          r["name"],
            "category":      r["category"],
            "sell_in":       _int(r["sell_in"]),
            "quality":       _int(r["quality"]),
            "unit_price":    _float(r["unit_price"]),
            "units_on_hand": _int(r["units_on_hand"]),
        }
        for r in inv_raw
    ]

    # sales: parse typed fields
    sales = [
        {
            "sale_id":    r["sale_id"],
            "date":       r["date"],
            "item_id":    r["item_id"],
            "units":      int(r["units"]),
            "unit_price": float(r["unit_price"]),
            "revenue":    float(r["revenue"]),
        }
        for r in sales_raw
    ]

    # ---- 1. dedup_inventory: keep first (item_id, date) ----
    seen: set[tuple] = set()
    clean_inv: list[dict] = []
    for row in sorted(inv, key=lambda r: (r["item_id"], r["date"])):
        key = (row["item_id"], row["date"])
        if key in seen:
            rec(row["item_id"], row["date"], "row", "duplicate", "removed", "dedup_inventory")
        else:
            seen.add(key)
            clean_inv.append(row)
    inv = clean_inv

    # ---- 2. dedup_sales: keep first sale_id ----
    seen_ids: set[str] = set()
    clean_sales: list[dict] = []
    for row in sales:
        if row["sale_id"] in seen_ids:
            rec(row["item_id"], row["date"], "row", "duplicate", "removed", "dedup_sales")
        else:
            seen_ids.add(row["sale_id"])
            clean_sales.append(row)
    sales = clean_sales

    # ---- 3. category_from_items ----
    for row in inv:
        correct = items[row["item_id"]]["category"]
        if row["category"] != correct:
            rec(row["item_id"], row["date"], "category", row["category"], correct, "category_from_items")
            row["category"] = correct

    # ---- 4. quality_from_price (A1) ----
    for row in inv:
        item = items[row["item_id"]]
        if item["category"] == "Legendary":
            continue
        q = row["quality"]
        if (q is None or q > 50) and row["unit_price"] is not None:
            recovered = round(row["unit_price"] * 50.0 / item["base_price"])
            rec(row["item_id"], row["date"], "quality", "" if q is None else q, recovered, "quality_from_price")
            row["quality"] = recovered

    # ---- 5. legendary_quality: must be 80 ----
    for row in inv:
        if items[row["item_id"]]["category"] == "Legendary" and row["quality"] != 80:
            rec(row["item_id"], row["date"], "quality", row["quality"], 80, "legendary_quality")
            row["quality"] = 80

    # ---- 6. unit_price_from_quality ----
    for row in inv:
        if row["unit_price"] is not None:
            continue
        item = items[row["item_id"]]
        if item["category"] == "Legendary":
            new_price = item["base_price"]
        elif row["quality"] is not None:
            new_price = round(item["base_price"] * row["quality"] / 50.0, 2)
        else:
            continue  # quality also missing; cannot recover
        rec(row["item_id"], row["date"], "unit_price", "", new_price, "unit_price_from_quality")
        row["unit_price"] = new_price

    # ---- 7. sell_in_from_prev ----
    # inv is already sorted by (item_id, date) from step 1
    by_item: dict[str, list[dict]] = defaultdict(list)
    for row in inv:
        by_item[row["item_id"]].append(row)

    for item_id, rows in by_item.items():
        item = items[item_id]
        for i, row in enumerate(rows):
            if row["sell_in"] is not None:
                continue
            if i == 0:
                new_si = item["initial_sell_in"]
            else:
                prev_si = rows[i - 1]["sell_in"]
                if prev_si is None:
                    continue  # previous row still unresolved (shouldn't happen processing in order)
                new_si = prev_si if item["category"] == "Legendary" else prev_si - 1
            rec(item_id, row["date"], "sell_in", "", new_si, "sell_in_from_prev")
            row["sell_in"] = new_si

    # ---- 8. stock_from_prev (A2) ----
    # Use cleaned sales (after dedup)
    daily_sold: dict[tuple, int] = defaultdict(int)
    for s in sales:
        daily_sold[(s["item_id"], s["date"])] += s["units"]

    for item_id, rows in by_item.items():
        item = items[item_id]
        for i, row in enumerate(rows):
            if row["units_on_hand"] is None or row["units_on_hand"] >= 0:
                continue
            sold = daily_sold.get((item_id, row["date"]), 0)
            if i == 0:
                new_oh = item["units_purchased"] - sold
            else:
                new_oh = rows[i - 1]["units_on_hand"] - sold
            rec(item_id, row["date"], "units_on_hand", row["units_on_hand"], new_oh, "stock_from_prev")
            row["units_on_hand"] = new_oh

    # ---- write output ----
    out.mkdir(exist_ok=True)

    _write(out / "items.csv", items_raw, list(items_raw[0].keys()))

    inv_fields = ["date", "item_id", "name", "category", "sell_in", "quality", "unit_price", "units_on_hand"]
    _write(out / "daily_inventory.csv", [
        {
            "date":          r["date"],
            "item_id":       r["item_id"],
            "name":          r["name"],
            "category":      r["category"],
            "sell_in":       _fmti(r["sell_in"]),
            "quality":       _fmti(r["quality"]),
            "unit_price":    _fmtf(r["unit_price"]),
            "units_on_hand": _fmti(r["units_on_hand"]),
        }
        for r in inv
    ], inv_fields)

    sales_fields = ["sale_id", "date", "item_id", "units", "unit_price", "revenue"]
    _write(out / "sales.csv", [
        {
            "sale_id":    r["sale_id"],
            "date":       r["date"],
            "item_id":    r["item_id"],
            "units":      r["units"],
            "unit_price": _fmtf(r["unit_price"]),
            "revenue":    _fmtf(r["revenue"]),
        }
        for r in sales
    ], sales_fields)

    changes_fields = ["item_id", "date", "column", "old_value", "new_value", "rule"]
    _write(out / "changes.csv", changes, changes_fields)

    # ---- summary ----
    counts = Counter(c["rule"] for c in changes)
    print(f"Wrote {len(inv)} inventory rows, {len(sales)} sales rows to {out}/")
    print(f"\nChanges by rule ({len(changes)} total):")
    for rule, n in sorted(counts.items()):
        print(f"  {rule:<30} {n}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--src", default="data")
    ap.add_argument("--out", default="data_cleaned")
    args = ap.parse_args()
    clean(Path(args.src), Path(args.out))


if __name__ == "__main__":
    main()
