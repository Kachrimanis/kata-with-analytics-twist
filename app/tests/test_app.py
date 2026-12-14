import sys
import types
import os
from streamlit.testing.v1 import AppTest

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "main.py")

_PAGES = [
    "tabs/renew.py",
    "tabs/quality.py",
    "tabs/measures.py",
    "tabs/trust.py",
]


def _cat_row(cat, ppg):
    return {"category": cat, "total_cost": 1000, "revenue": 1000 * (1 + ppg),
            "profit_per_gold": ppg}


def _obs_row(cat, obs, exc):
    return {"category": cat, "total_cost": 1000,
            "obsolescence_gold": obs * 1000, "excess_gold": exc * 1000,
            "obsolescence_per_gold": obs, "excess_per_gold": exc}


def _shelf_row(cat, days):
    return {"category": cat, "total_unit_days": 100, "total_units_sold": 10,
            "days_per_unit_sold": days}


def _val_row(cat, vc):
    return {"category": cat, "total_cost": 1000, "revenue_at_arrival": 900,
            "actual_revenue": 900 + vc, "value_change": vc,
            "value_change_per_gold": vc / 1000}


_CATS = ["Aged Brie", "Backstage Pass", "Conjured", "Legendary", "Normal"]
_KPI1 = [_cat_row(c, p) for c, p in
         zip(_CATS, [0.848, 0.051, -0.030, 0.4, -0.338])]
_KPI2 = [_obs_row(c, o, e) for c, o, e in
         zip(_CATS, [0, 0, 0.577, 0, 0.3], [0.1, 0.1, 0, 0.1, 0])]
_KPI3 = [_shelf_row(c, d) for c, d in zip(_CATS, [5, 3, 8, 50, 6])]
_KPI4 = [_val_row(c, v) for c, v in zip(_CATS, [50, 10, -20, 0, -40])]


def _mock_kpis_module():
    m = types.ModuleType("kpis")
    m.load_connection = lambda *a, **kw: None
    m.kpi1_gross_profit = lambda *a: list(_KPI1)
    m.kpi2_excess_obsolescence = lambda *a: list(_KPI2)
    m.kpi3_days_on_shelf = lambda *a: list(_KPI3)
    m.kpi4_value_change = lambda *a: list(_KPI4)
    m.kpi5_quality_buckets = lambda *a, **kw: [
        {"quality_min": 0, "quality_max": 39, "lots": 5, "profit_per_gold": -0.3},
        {"quality_min": 40, "quality_max": 50, "lots": 5, "profit_per_gold": 0.4},
    ]
    m.breakeven = lambda *a, **kw: [
        {"breakeven_unit_cost": 9.80, "actual_unit_cost": 10.11}]
    m.lot_detail = lambda *a, **kw: [
        {"item_id": "X1", "product": "Mana Cake", "initial_quality": 30,
         "profit_per_gold": -0.2},
        {"item_id": "X2", "product": "Mana Cake", "initial_quality": 45,
         "profit_per_gold": 0.3},
    ]
    m.pick_decay_lot = lambda *a, **kw: None
    m.quality_series = lambda *a, **kw: [
        {"date": "2026-09-01", "quality": 40},
        {"date": "2026-09-02", "quality": 35},
    ]
    m.gold_back_per_100 = lambda ratio: None if ratio is None else round(100 * (1 + ratio))
    m.per_100 = lambda ratio: None if ratio is None else round(ratio * 100)
    m.quality_floor_split = lambda *a, **kw: {
        "at_or_above": {"lots": 27, "profitable_lots": 19, "gold_back_per_100": 141},
        "below": {"lots": 38, "profitable_lots": 11, "gold_back_per_100": 66},
    }
    m.conjured_products = lambda *a, **kw: ["Conjured Mana Cake"]
    m.dead_stock_units = lambda *a, **kw: 42
    m.breakeven_savings_per_100 = lambda *a, **kw: 3
    return m


def _mock_profile_module():
    m = types.ModuleType("profile_data")
    m.run_checks = lambda *a, **kw: []
    m.RULE_INFO = {}
    return m


def _mock_compare_module():
    m = types.ModuleType("compare_data")
    m.compare_summary = lambda *a, **kw: {
        "inventory_matched": 5000,
        "inventory_differing": 0,
        "inventory_categories": [],
        "inventory_left_only": 0,
        "inventory_right_only": 120,
        "inventory_right_only_dates": ["2026-09-18"],
        "sales_legacy_only": 0,
        "sales_corrected_only": 0,
        "sales_value_diff": 0,
    }
    return m


def _apply_mocks(monkeypatch):
    monkeypatch.setitem(sys.modules, "kpis", _mock_kpis_module())
    monkeypatch.setitem(sys.modules, "profile_data", _mock_profile_module())
    monkeypatch.setitem(sys.modules, "compare_data", _mock_compare_module())


def test_app_starts(monkeypatch):
    _apply_mocks(monkeypatch)
    at = AppTest.from_file(MAIN_PATH, default_timeout=30)
    at.run()
    assert not at.exception, at.exception


def test_all_pages_render(monkeypatch):
    """Every page renders without an unhandled exception."""
    _apply_mocks(monkeypatch)
    at = AppTest.from_file(MAIN_PATH, default_timeout=30)
    at.run()
    assert not at.exception, f"default page: {at.exception}"

    for page in _PAGES[1:]:
        at.switch_page(page).run()
        assert not at.exception, f"{page}: {at.exception}"
