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


def _mock_kpis_module():
    m = types.ModuleType("kpis")
    m.load_connection = lambda *a, **kw: None
    m.kpi1_gross_profit = lambda *a: []
    m.kpi2_excess_obsolescence = lambda *a: []
    m.kpi3_days_on_shelf = lambda *a: []
    m.kpi4_value_change = lambda *a: []
    m.kpi5_quality_buckets = lambda *a, **kw: []
    m.breakeven = lambda *a, **kw: []
    m.lot_detail = lambda *a, **kw: []
    m.pick_decay_lot = lambda *a, **kw: None
    m.quality_series = lambda *a, **kw: []
    m.gold_back_per_100 = lambda ratio: None if ratio is None else round(100 * (1 + ratio))
    m.per_100 = lambda ratio: None if ratio is None else round(ratio * 100)
    m.quality_floor_split = lambda *a, **kw: {
        "at_or_above": {"lots": 0, "profitable_lots": 0, "gold_back_per_100": None},
        "below": {"lots": 0, "profitable_lots": 0, "gold_back_per_100": None},
    }
    m.conjured_products = lambda *a, **kw: []
    m.dead_stock_units = lambda *a, **kw: 0
    return m


def _mock_profile_module():
    m = types.ModuleType("profile_data")
    m.run_checks = lambda *a, **kw: []
    m.RULE_INFO = {}
    return m


def _mock_compare_module():
    m = types.ModuleType("compare_data")
    m.compare_summary = lambda *a, **kw: {
        "inventory_matched": 0,
        "inventory_differing": 0,
        "inventory_categories": [],
        "inventory_left_only": 0,
        "inventory_right_only": 0,
        "inventory_right_only_dates": [],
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
