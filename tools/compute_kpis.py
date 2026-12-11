#!/usr/bin/env python3
"""Compute and print Gilded Rose KPIs for data_corrected vs data_legacy_clean."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "analytics"))

import kpis

CORRECTED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_corrected"))
LEGACY_DIR    = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_legacy_clean"))

# Categories shown in the main comparison (Legendary shown separately)
MAIN_CATS = ["Aged Brie", "Backstage Pass", "Conjured", "Normal"]


def _by_cat(rows):
    return {r["category"]: r for r in rows}


def _fmt(val, fmt=".3f"):
    if val is None:
        return "N/A"
    try:
        return f"{val:{fmt}}"
    except (TypeError, ValueError):
        return str(val)


def _header(title):
    bar = "=" * 72
    print(f"\n{bar}\n{title}\n{bar}")


def _section(title):
    print(f"\n-- {title} --")


def _print_kpi1(c_k1, l_k1, c_st, l_st):
    _section("KPI 1: Gross profit per gold invested  (lagging)")
    print("  profit = (revenue - COGS - write-off cost) / total capital deployed")
    print("  Unsold sellable stock (quality>0 at month end) is not counted as a loss.")
    print()
    w = 18
    print(f"  {'Category':<{w}} {'Corr':>8} {'Legcy':>8}  {'ST(C)':>7} {'ST(L)':>7}")
    print(f"  {'-'*w} {'-'*8} {'-'*8}  {'-'*7} {'-'*7}")
    for cat in MAIN_CATS:
        c = c_k1.get(cat, {})
        l = l_k1.get(cat, {})
        cs = c_st.get(cat, {})
        ls = l_st.get(cat, {})
        note = "  <- engine bug flips this" if cat == "Conjured" else ""
        print(f"  {cat:<{w}} {_fmt(c.get('profit_per_gold'), '+.3f'):>8} "
              f"{_fmt(l.get('profit_per_gold'), '+.3f'):>8}  "
              f"{_fmt(cs.get('sell_through'), '.1%'):>7} "
              f"{_fmt(ls.get('sell_through'), '.1%'):>7}{note}")


def _print_kpi2(c_k2, l_k2):
    _section("KPI 2: Excess & Obsolescence per gold invested  (lagging)")
    print("  obsolescence: quality-0 unsold stock at month end, as share of capital deployed")
    print("  excess: quality>0 unsold stock at month end, as share of capital deployed")
    print()
    w = 18
    print(f"  {'Category':<{w}} {'obs(C)':>8} {'obs(L)':>8}  {'exc(C)':>8} {'exc(L)':>8}")
    print(f"  {'-'*w} {'-'*8} {'-'*8}  {'-'*8} {'-'*8}")
    for cat in MAIN_CATS:
        c = c_k2.get(cat, {})
        l = l_k2.get(cat, {})
        print(f"  {cat:<{w}} "
              f"{_fmt(c.get('obsolescence_per_gold'), '.3f'):>8} "
              f"{_fmt(l.get('obsolescence_per_gold'), '.3f'):>8}  "
              f"{_fmt(c.get('excess_per_gold'), '.3f'):>8} "
              f"{_fmt(l.get('excess_per_gold'), '.3f'):>8}")


def _print_kpi3(c_k3, l_k3):
    _section("KPI 3: Days of sellable inventory per unit sold  (lagging)")
    print("  Higher = stock sits longer before selling.")
    print("  For Aged Brie the direction is reversed: more days means more value gained.")
    print()
    w = 18
    print(f"  {'Category':<{w}} {'Corr':>8} {'Legcy':>8}")
    print(f"  {'-'*w} {'-'*8} {'-'*8}")
    for cat in MAIN_CATS:
        c = c_k3.get(cat, {})
        l = l_k3.get(cat, {})
        note = "  (direction reversed)" if cat == "Aged Brie" else ""
        print(f"  {cat:<{w}} "
              f"{_fmt(c.get('days_per_unit_sold'), '.1f'):>8} "
              f"{_fmt(l.get('days_per_unit_sold'), '.1f'):>8}{note}")


def _print_kpi4(c_k4, l_k4):
    _section("KPI 4: Value gained/lost vs arrival price per gold  (lagging)")
    print("  arrival_price = base_price * initial_quality / 50 per lot.")
    print("  Negative = sold below arrival quality (decay). Positive = gained while aging.")
    print()
    w = 18
    print(f"  {'Category':<{w}} {'Corr':>8} {'Legcy':>8}")
    print(f"  {'-'*w} {'-'*8} {'-'*8}")
    for cat in MAIN_CATS:
        c = c_k4.get(cat, {})
        l = l_k4.get(cat, {})
        print(f"  {cat:<{w}} "
              f"{_fmt(c.get('value_change_per_gold'), '+.3f'):>8} "
              f"{_fmt(l.get('value_change_per_gold'), '+.3f'):>8}")


def _print_legendary(c_k1, c_k2, c_k3, c_k4):
    _section("LEGENDARY (Sulfuras) - shown separately, not in comparison")
    print("  5 units at 300g each, quality always 80, demand near zero.")
    cat = "Legendary"
    r1 = c_k1.get(cat, {})
    r2 = c_k2.get(cat, {})
    r3 = c_k3.get(cat, {})
    r4 = c_k4.get(cat, {})
    print(f"  KPI 1 profit/gold:          {_fmt(r1.get('profit_per_gold'), '+.3f')}")
    print(f"  KPI 2 obsolescence/gold:    {_fmt(r2.get('obsolescence_per_gold'), '.3f')}")
    print(f"  KPI 2 excess/gold:          {_fmt(r2.get('excess_per_gold'), '.3f')}")
    print(f"  KPI 3 days/unit sold:       {_fmt(r3.get('days_per_unit_sold'), '.1f')}")
    print(f"  KPI 4 value change/gold:    {_fmt(r4.get('value_change_per_gold'), '+.3f')}")


def _print_kpi5(conn_c, c_k1):
    _section("KPI 5: Quality on arrival  (leading indicator, Conjured / corrected data)")
    print("  Allison observes initial_quality on day 1 of each lot's arrival.")
    print("  Uses the same profit formula as KPI 1.")
    print()
    for b in (5, 10):
        rows = kpis.kpi5_quality_buckets(conn_c, bucket_size=b)
        print(f"  Buckets of {b}:")
        print(f"  {'quality':<10} {'lots':>5} {'profit/gold':>12}")
        print(f"  {'-'*10} {'-'*5} {'-'*12}")
        for r in rows:
            qrange = f"{r['quality_min']}-{r['quality_max']}"
            print(f"  {qrange:<10} {r['lots']:>5} {_fmt(r['profit_per_gold'], '+.3f'):>12}")
        print()

    be = kpis.conjured_breakeven(conn_c)
    if be:
        r = be[0]
        brie = c_k1.get("Aged Brie", {}).get("profit_per_gold")
        print(f"  Break-even unit cost: {r['breakeven_unit_cost']:.2f} gold")
        print(f"  Actual avg unit cost: {r['actual_unit_cost']:.2f} gold")
        print()
        print(f"  At break-even, profit/gold = 0. The same capital in Aged Brie")
        if brie is not None:
            print(f"  returns {brie:+.3f}/gold. A lower price alone does not make Conjured")
        print(f"  competitive. The quality threshold (>=40) is the stronger condition:"
              "\n  it selects lots that actually make money, not just lose less.")


def main():
    print(f"Loading {CORRECTED_DIR} ...")
    conn_c = kpis.load_connection(CORRECTED_DIR)
    print(f"Loading {LEGACY_DIR} ...")
    conn_l = kpis.load_connection(LEGACY_DIR)

    c_k1 = _by_cat(kpis.kpi1_gross_profit(conn_c))
    l_k1 = _by_cat(kpis.kpi1_gross_profit(conn_l))
    c_st = _by_cat(kpis.sell_through(conn_c))
    l_st = _by_cat(kpis.sell_through(conn_l))
    c_k2 = _by_cat(kpis.kpi2_excess_obsolescence(conn_c))
    l_k2 = _by_cat(kpis.kpi2_excess_obsolescence(conn_l))
    c_k3 = _by_cat(kpis.kpi3_days_on_shelf(conn_c))
    l_k3 = _by_cat(kpis.kpi3_days_on_shelf(conn_l))
    c_k4 = _by_cat(kpis.kpi4_value_change(conn_c))
    l_k4 = _by_cat(kpis.kpi4_value_change(conn_l))

    _header("GILDED ROSE KPI REPORT   data_corrected  vs  data_legacy_clean")

    _print_kpi1(c_k1, l_k1, c_st, l_st)
    _print_kpi2(c_k2, l_k2)
    _print_kpi3(c_k3, l_k3)
    _print_kpi4(c_k4, l_k4)
    _print_legendary(c_k1, c_k2, c_k3, c_k4)
    _print_kpi5(conn_c, c_k1)

    conn_c.close()
    conn_l.close()


if __name__ == "__main__":
    main()
