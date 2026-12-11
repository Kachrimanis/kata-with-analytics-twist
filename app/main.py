import sys
import os
import streamlit as st

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_analytics = os.path.join(REPO_ROOT, "analytics")
if _analytics not in sys.path:
    sys.path.insert(0, _analytics)

import kpis as _kpis
from tabs import decision, delivery, kpis as kpis_tab, data_quality

st.set_page_config(
    page_title="The Gilded Rose Ledger",
    layout="wide",
)

# To add a tab: one import above, one entry here.
_TABS = [
    ("Should we renew?",              decision),
    ("Check a delivery",              delivery),
    ("How do the categories compare?", kpis_tab),
    ("Can we trust the numbers?",     data_quality),
]

_CSS = """
<style>
footer {visibility: hidden;}
</style>
"""

st.markdown(_CSS, unsafe_allow_html=True)
st.markdown(
    '<p style="font-family: Georgia, serif; font-size: 1.4rem; '
    'color: var(--text-color); margin: 0 0 0.25rem 0;">'
    '\U0001F4D6 The Gilded Rose Ledger</p>',
    unsafe_allow_html=True,
)


def _find_crossover(kpi5):
    profitable = [
        b["quality_min"] for b in kpi5
        if b.get("profit_per_gold") is not None and b["profit_per_gold"] >= 0
    ]
    return min(profitable) if profitable else None


@st.cache_data
def _load_all_data():
    data_c = os.path.join(REPO_ROOT, "data_corrected")
    data_l = os.path.join(REPO_ROOT, "data_legacy_clean")
    conn_c = _kpis.load_connection(data_c)
    conn_l = _kpis.load_connection(data_l)
    kpi5 = _kpis.kpi5_quality_buckets(conn_c)
    return {
        "kpi1_corrected": _kpis.kpi1_gross_profit(conn_c),
        "kpi1_legacy":    _kpis.kpi1_gross_profit(conn_l),
        "kpi2_corrected": _kpis.kpi2_excess_obsolescence(conn_c),
        "kpi2_legacy":    _kpis.kpi2_excess_obsolescence(conn_l),
        "kpi3_corrected": _kpis.kpi3_days_on_shelf(conn_c),
        "kpi3_legacy":    _kpis.kpi3_days_on_shelf(conn_l),
        "kpi4_corrected": _kpis.kpi4_value_change(conn_c),
        "kpi4_legacy":    _kpis.kpi4_value_change(conn_l),
        "kpi5":           kpi5,
        "breakeven":      _kpis.breakeven(conn_c),
        "lot_detail":     _kpis.lot_detail(conn_c),
        "crossover_quality": _find_crossover(kpi5),
    }


data = _load_all_data()

for tab, (label, mod) in zip(st.tabs([label for label, _ in _TABS]), _TABS):
    with tab:
        mod.render(data)
