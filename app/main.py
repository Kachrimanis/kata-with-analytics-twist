import sys
import os
from pathlib import Path
import streamlit as st

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_analytics = os.path.join(REPO_ROOT, "analytics")
_tools = os.path.join(REPO_ROOT, "tools")
for _p in (_analytics, _tools):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kpis as _kpis
import profile_data as _profile
import compare_data as _compare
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
_BOOK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" '
    'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" '
    'stroke-linejoin="round" style="vertical-align: -3px; margin-right: 6px;">'
    '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>'
    '<path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>'
    '</svg>'
)
st.markdown(
    f'<p style="font-family: Georgia, serif; font-size: 1.4rem; '
    f'color: var(--text-color); margin: 0 0 0.25rem 0;">'
    f'{_BOOK_SVG}The Gilded Rose Ledger</p>',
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
    data_raw = os.path.join(REPO_ROOT, "data")
    conn_c = _kpis.load_connection(data_c)
    conn_l = _kpis.load_connection(data_l)
    kpi5 = _kpis.kpi5_quality_buckets(conn_c)

    lot_id = _kpis.pick_decay_lot(conn_c)
    decay_chart = None
    if lot_id is not None:
        decay_chart = {
            "item_id": lot_id,
            "corrected": _kpis.quality_series(conn_c, lot_id),
            "legacy": _kpis.quality_series(conn_l, lot_id),
        }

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
        "profile_violations": _profile.run_checks(Path(data_raw)),
        "comparison":     _compare.compare_summary(
                              Path(data_l), Path(data_c)),
        "decay_chart":    decay_chart,
    }


data = _load_all_data()

for tab, (label, mod) in zip(st.tabs([label for label, _ in _TABS]), _TABS):
    with tab:
        mod.render(data)
