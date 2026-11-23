# -*- coding: utf-8 -*-
"""
Generate the Gilded Rose trading dataset.

The simulation uses the GildedRose engine found in python/gilded_rose.py to
age the inventory day by day. Whatever that engine does is what ends up in
the data. In other words: the dataset is only as trustworthy as the engine.

Usage:
    python tools/generate_dataset.py                 # clean data from your engine
    python tools/generate_dataset.py --dirty         # also inject raw-feed noise
    python tools/generate_dataset.py --out my_data   # choose output directory

Determinism: all randomness is seeded per (item, day), so two runs with the
same engine produce identical files, and two runs with different engines
differ only where the engine behaves differently.
"""

import argparse
import csv
import datetime as dt
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))

from gilded_rose import GildedRose, Item  # noqa: E402

SEED = 1742
START_DATE = dt.date(2026, 9, 1)
DAYS = 30
N_ITEMS = 200

# Catalogue: name, category, supplier, base price at quality 50,
# unit cost, typical daily demand, initial sell_in range, initial quality range
CATALOGUE = [
    ("+5 Dexterity Vest", "Normal", "Ironforge Outfitters", 40.0, 14.0, 1.2, (8, 20), (20, 40)),
    ("Elixir of the Mongoose", "Normal", "Ironforge Outfitters", 25.0, 8.0, 1.6, (4, 15), (10, 35)),
    ("Traveller's Cloak", "Normal", "Ironforge Outfitters", 30.0, 10.0, 1.0, (10, 25), (25, 45)),
    ("Aged Brie", "Aged Brie", "Dairy of the Vale", 18.0, 6.0, 1.8, (2, 15), (0, 20)),
    ("Sulfuras, Hand of Ragnaros", "Legendary", "Molten Core Relics", 500.0, 300.0, 0.03, (0, 0), (80, 80)),
    ("Backstage passes to a TAFKAL80ETC concert", "Backstage Pass", "TAFKAL80ETC Promotions",
     60.0, 22.0, 1.4, (5, 25), (10, 30)),
    ("Conjured Mana Cake", "Conjured", "Arcane Conjurers Guild", 35.0, 9.0, 1.5, (3, 12), (25, 45)),
    ("Conjured Healing Draught", "Conjured", "Arcane Conjurers Guild", 45.0, 12.0, 1.2, (5, 15), (30, 50)),
]
# Share of the item count per catalogue line (sums to 1.0)
WEIGHTS = [0.12, 0.12, 0.10, 0.12, 0.04, 0.15, 0.18, 0.17]


def unit_price(base_price, quality, category):
    """Shelf price follows quality. Legendary items have a fixed price."""
    if category == "Legendary":
        return base_price
    return round(base_price * min(quality, 50) / 50.0, 2)


def build_items(rng):
    rows = []
    names = rng.choices(range(len(CATALOGUE)), weights=WEIGHTS, k=N_ITEMS)
    for idx, cat_idx in enumerate(names, start=1):
        name, category, supplier, base, cost, demand, si_rng, q_rng = CATALOGUE[cat_idx]
        rows.append({
            "item_id": "GR-%04d" % idx,
            "name": name,
            "category": category,
            "supplier": supplier,
            "purchase_date": (START_DATE - dt.timedelta(days=rng.randint(0, 3))).isoformat(),
            "units_purchased": rng.randint(8, 30) if category != "Legendary" else 1,
            "unit_cost": cost,
            "base_price": base,
            "daily_demand": demand,
            "initial_sell_in": rng.randint(*si_rng),
            "initial_quality": rng.randint(*q_rng),
        })
    return rows


def simulate(items_meta):
    """Run the engine for DAYS days and record inventory and sales."""
    items = [Item(m["name"], m["initial_sell_in"], m["initial_quality"]) for m in items_meta]
    stock = [m["units_purchased"] for m in items_meta]
    engine = GildedRose(items)
    inventory, sales = [], []
    sale_no = 0
    for day in range(DAYS):
        date = (START_DATE + dt.timedelta(days=day)).isoformat()
        for i, (meta, item) in enumerate(zip(items_meta, items)):
            rng = random.Random("%s-%s-%s" % (SEED, meta["item_id"], day))
            price = unit_price(meta["base_price"], item.quality, meta["category"])
            # Demand falls with quality; nothing worth zero sells
            appetite = meta["daily_demand"] * (item.quality / 50.0 if meta["category"] != "Legendary" else 1)
            wanted = sum(1 for _ in range(4) if rng.random() < appetite / 4.0)
            sold = min(wanted, stock[i]) if item.quality > 0 else 0
            stock[i] -= sold
            if sold:
                sale_no += 1
                sales.append({
                    "sale_id": "S-%06d" % sale_no,
                    "date": date,
                    "item_id": meta["item_id"],
                    "units": sold,
                    "unit_price": price,
                    "revenue": round(sold * price, 2),
                })
            inventory.append({
                "date": date,
                "item_id": meta["item_id"],
                "name": item.name,
                "category": meta["category"],
                "sell_in": item.sell_in,
                "quality": item.quality,
                "unit_price": price,
                "units_on_hand": stock[i],
            })
        engine.update_quality()
    return inventory, sales


def inject_noise(inventory, sales, rng):
    """Raw-feed problems a careful analyst is expected to notice and handle."""
    n = len(inventory)
    # 1. duplicated rows
    for idx in rng.sample(range(n), 12):
        inventory.append(dict(inventory[idx]))
    # 2. quality above the cap for non-legendary items
    for idx in rng.sample(range(n), 6):
        if inventory[idx]["category"] != "Legendary":
            inventory[idx]["quality"] = rng.randint(51, 64)
    # 3. a legendary item that "changed"
    for row in inventory:
        if row["category"] == "Legendary":
            row["quality"] = 79
            break
    # 4. negative stock
    for idx in rng.sample(range(n), 4):
        inventory[idx]["units_on_hand"] = -rng.randint(1, 5)
    # 5. missing values
    for idx in rng.sample(range(n), 15):
        inventory[idx][rng.choice(["quality", "unit_price", "sell_in"])] = ""
    # 6. inconsistent category spelling
    for idx in rng.sample(range(n), 20):
        inventory[idx]["category"] = {
            "Aged Brie": "aged brie", "Conjured": "CONJURED", "Backstage Pass": "Backstage-Pass",
        }.get(inventory[idx]["category"], inventory[idx]["category"])
    # 7. one missing day in the feed (outage)
    gap = (START_DATE + dt.timedelta(days=17)).isoformat()
    inventory[:] = [r for r in inventory if r["date"] != gap]
    # 8. a duplicated sale line
    sales.append(dict(sales[rng.randrange(len(sales))]))
    rng.shuffle(inventory)
    return inventory, sales


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=os.path.join(HERE, "..", "data"))
    parser.add_argument("--dirty", action="store_true", help="inject raw-feed data quality issues")
    args = parser.parse_args(argv)

    rng = random.Random(SEED)
    items_meta = build_items(rng)
    inventory, sales = simulate(items_meta)
    if args.dirty:
        inventory, sales = inject_noise(inventory, sales, random.Random(SEED + 1))

    os.makedirs(args.out, exist_ok=True)
    write_csv(os.path.join(args.out, "items.csv"), items_meta, list(items_meta[0].keys()))
    write_csv(os.path.join(args.out, "daily_inventory.csv"), inventory, list(inventory[0].keys()))
    write_csv(os.path.join(args.out, "sales.csv"), sales, list(sales[0].keys()))
    print("Wrote %d items, %d inventory rows, %d sales to %s"
          % (len(items_meta), len(inventory), len(sales), os.path.abspath(args.out)))


if __name__ == "__main__":
    main()
