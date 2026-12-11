import sys
import types
import os
from streamlit.testing.v1 import AppTest

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "main.py")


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
    return m


def test_app_starts(monkeypatch):
    monkeypatch.setitem(sys.modules, "kpis", _mock_kpis_module())
    at = AppTest.from_file(MAIN_PATH, default_timeout=30)
    at.run()
    assert not at.exception, at.exception


def test_all_tabs_render(monkeypatch):
    monkeypatch.setitem(sys.modules, "kpis", _mock_kpis_module())
    at = AppTest.from_file(MAIN_PATH, default_timeout=30)
    at.run()
    assert not at.exception
    # decision tab: empty data triggers the error guard
    assert any("Data not loaded" in e.value for e in at.error)
    # stub tabs render their titles
    titles = [t.value for t in at.title]
    assert "How do the categories compare?" in titles
    assert "Can we trust the numbers?" in titles
