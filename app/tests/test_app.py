import sys
import types
import os
import pytest
from streamlit.testing.v1 import AppTest

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "main.py")

FIXTURE_DATA = {
    "kpi1_corrected": [],
    "kpi1_legacy":    [],
    "kpi2_corrected": [],
    "kpi2_legacy":    [],
    "kpi3_corrected": [],
    "kpi3_legacy":    [],
    "kpi4_corrected": [],
    "kpi4_legacy":    [],
    "kpi5":           [],
    "breakeven":      [],
}


def _mock_kpis_module():
    m = types.ModuleType("kpis")
    m.load_connection = lambda *a, **kw: None
    m.kpi1_gross_profit = lambda *a: []
    m.kpi2_excess_obsolescence = lambda *a: []
    m.kpi3_days_on_shelf = lambda *a: []
    m.kpi4_value_change = lambda *a: []
    m.kpi5_quality_buckets = lambda *a: []
    m.conjured_breakeven = lambda *a: []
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
    titles = [t.value for t in at.title]
    assert "Should we renew?" in titles
    assert "What did each category earn?" in titles
    assert "Can we trust these numbers?" in titles
    assert "Is this lot worth buying?" in titles
