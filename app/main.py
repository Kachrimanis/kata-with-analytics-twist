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
_app_dir = os.path.dirname(os.path.abspath(__file__))
if _app_dir not in sys.path:
    sys.path.insert(0, _app_dir)

from theme import QUALITY_FLOOR

st.set_page_config(
    page_title="The Gilded Rose Ledger",
    page_icon=":material/menu_book:",
    layout="wide",
)

st.markdown(
    "<style>.block-container {padding-top: 1rem;}</style>",
    unsafe_allow_html=True,
)
st.title("The Gilded Rose Ledger", icon=":material/menu_book:")


@st.cache_data
def _load_all_data():
    data_c = os.path.join(REPO_ROOT, "data_corrected")
    data_l = os.path.join(REPO_ROOT, "data_legacy_clean")
    data_cl = os.path.join(REPO_ROOT, "data_cleaned")
    data_raw = os.path.join(REPO_ROOT, "data")
    conn_c = _kpis.load_connection(data_c)
    conn_l = _kpis.load_connection(data_l)
    kpi5 = _kpis.kpi5_quality_buckets(conn_c)

    lot_id = _kpis.pick_decay_lot(conn_c)
    decay_chart = None
    if lot_id is not None:
        name_row = conn_c.execute(
            "SELECT name FROM items WHERE item_id = ?", [lot_id]
        ).fetchone()
        decay_chart = {
            "item_id": lot_id,
            "item_name": name_row[0] if name_row else lot_id,
            "corrected": _kpis.quality_series(conn_c, lot_id),
            "legacy": _kpis.quality_series(conn_l, lot_id),
        }

    # crossover for old tabs (will be removed in later commits)
    profitable = [
        b["quality_min"] for b in kpi5
        if b.get("profit_per_gold") is not None and b["profit_per_gold"] >= 0
    ]
    crossover = min(profitable) if profitable else None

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
        "crossover_quality": crossover,
        "profile_violations": _profile.run_checks(Path(data_raw)),
        "comparison":     _compare.compare_summary(
                              Path(data_l), Path(data_c)),
        "comparison_a":   _compare.compare_summary(
                              Path(data_cl), Path(data_l))
                          if os.path.isdir(data_cl) else None,
        "decay_chart":    decay_chart,
        "dead_stock_legacy":    _kpis.dead_stock_units(conn_l),
        "dead_stock_corrected": _kpis.dead_stock_units(conn_c),
        "floor_split":    _kpis.quality_floor_split(
                              conn_c, floor=QUALITY_FLOOR),
        "conjured_products": _kpis.conjured_products(conn_c),
    }


@st.cache_data
def _floor_split(floor, product=None):
    data_c = os.path.join(REPO_ROOT, "data_corrected")
    conn = _kpis.load_connection(data_c)
    return _kpis.quality_floor_split(conn, floor=floor, product=product)


data = _load_all_data()
data["floor_split_fn"] = _floor_split
data["floor_split_product_fn"] = lambda floor, product: _floor_split(floor, product)

pg_renew = st.Page("tabs/renew.py",
                    title="Should we renew?", url_path="renew", default=True)
pg_quality = st.Page("tabs/quality.py",
                     title="What quality to ask for?", url_path="quality")
pg_measures = st.Page("tabs/measures.py",
                      title="The five measures", url_path="measures")
pg_trust = st.Page("tabs/trust.py",
                   title="Can we trust the data?", url_path="trust")

data["pages"] = {
    "renew": pg_renew,
    "quality": pg_quality,
    "measures": pg_measures,
    "trust": pg_trust,
}

st.session_state["app_data"] = data

pg = st.navigation(
    [pg_renew, pg_quality, pg_measures, pg_trust],
    position="top",
)
pg.run()
