import sys
import os
from pathlib import Path
import streamlit as st

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_analytics = os.path.join(REPO_ROOT, "analytics")
_tools = os.path.join(REPO_ROOT, "tools")
_repo_root_path = REPO_ROOT
for _p in (_analytics, _tools, _repo_root_path):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Build data folders on first run (Streamlit Cloud has no Make / git history).
for _folder in ("data_corrected", "data_cleaned", "data_legacy_clean"):
    if not os.path.isdir(os.path.join(REPO_ROOT, _folder)):
        from build_data import build_all
        build_all()
        break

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
    "<style>.block-container {padding-top: 1.5rem;}</style>",
    unsafe_allow_html=True,
)
_title_left, _title_right = st.columns([5, 1], vertical_alignment="bottom")
with _title_left:
    st.title("The Gilded Rose Ledger", icon=":material/menu_book:")


# ---------------------------------------------------------------------------
# Ask-a-question dialog (AI agent)
# ---------------------------------------------------------------------------

def _has_api_key():
    from agent.config import API_KEY
    return bool(API_KEY)


def _read_eval_report():
    """Return the eval report text, or a fallback message."""
    path = os.path.join(REPO_ROOT, "agent", "eval_report.md")
    if os.path.isfile(path):
        return Path(path).read_text()
    return (
        "No eval report found yet. Run `gmake eval` to generate one."
    )


@st.dialog("Ask a question", width="large")
def _ask_dialog():
    if not _has_api_key():
        st.markdown(
            "The AI assistant needs an API key. "
            "Add `ANTHROPIC_API_KEY` to `.env` (local) "
            "or to Streamlit secrets (cloud)."
        )
        st.markdown("")
        st.markdown("**Example questions and answers from the eval run:**")
        st.code(_read_eval_report(), language="markdown")
        return

    # A form so that pressing Enter submits the question.
    with st.form("ask_form", border=False, clear_on_submit=True):
        question = st.text_input(
            "Question",
            placeholder="What do you want to know about the inn's data?",
            label_visibility="collapsed",
        )
        asked = st.form_submit_button(
            "Ask", icon=":material/send:", use_container_width=True,
        )

    if not asked or not question:
        return

    st.markdown(f"**{question}**")

    with st.spinner("Thinking..."):
        from agent.agent import ask as agent_ask
        result = agent_ask(question)

    import json as _json
    import pandas as _pd

    # Show the answer
    if result.refusal:
        st.markdown(result.answer)
        return

    # Flag if any tool call used run_sql (a query the assistant wrote)
    sql_used = any(tc.tool == "run_sql" for tc in result.tool_trace)
    if sql_used:
        st.caption(
            "Computed by a query the assistant wrote. Check it below."
        )
    st.markdown(result.answer)

    # Unverified numbers warning
    if result.unverified_numbers:
        st.caption(
            "Not checked: "
            + ", ".join(result.unverified_numbers)
            + " (not in what the tools returned)"
        )

    # Tool trace
    if result.tool_trace:
        with st.expander("How was this computed?"):
            for i, tc in enumerate(result.tool_trace, 1):
                st.markdown(f"**{i}. {tc.tool}**")
                if tc.tool == "run_sql":
                    sql_input = tc.input.get("sql", "")
                    st.code(sql_input, language="sql")
                elif tc.input:
                    st.text(
                        ", ".join(f"{k}={v}" for k, v in tc.input.items())
                    )
                # Show output as a table when it parses as a list of dicts.
                try:
                    parsed = _json.loads(tc.output)
                    if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                        st.dataframe(
                            _pd.DataFrame(parsed),
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.text(str(parsed)[:2000])
                except Exception:
                    st.text(tc.output[:2000])
                if i < len(result.tool_trace):
                    st.markdown("---")


with _title_right:
    if st.button("Ask a question", icon=":material/chat:", type="primary"):
        _ask_dialog()


@st.cache_data
def _load_all_data():
    data_c = os.path.join(REPO_ROOT, "data_corrected")
    data_l = os.path.join(REPO_ROOT, "data_legacy_clean")
    data_cl = os.path.join(REPO_ROOT, "data_cleaned")
    data_raw = os.path.join(REPO_ROOT, "data")
    conn_c = _kpis.load_connection(data_c)
    conn_l = _kpis.load_connection(data_l)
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

    return {
        "kpi1_corrected": _kpis.kpi1_gross_profit(conn_c),
        "kpi1_legacy":    _kpis.kpi1_gross_profit(conn_l),
        "kpi2_corrected": _kpis.kpi2_excess_obsolescence(conn_c),
        "kpi2_legacy":    _kpis.kpi2_excess_obsolescence(conn_l),
        "kpi3_corrected": _kpis.kpi3_days_on_shelf(conn_c),
        "kpi3_legacy":    _kpis.kpi3_days_on_shelf(conn_l),
        "kpi4_corrected": _kpis.kpi4_value_change(conn_c),
        "kpi4_legacy":    _kpis.kpi4_value_change(conn_l),
        "breakeven":      _kpis.breakeven(conn_c),
        "lot_detail":     _kpis.lot_detail(conn_c),
        "profile_violations": _profile.run_checks(Path(data_raw)),
        "comparison_a":   _compare.compare_summary(
                              Path(data_cl), Path(data_l))
                          if os.path.isdir(data_cl) else None,
        "decay_chart":    decay_chart,
        "dead_stock_legacy":    _kpis.dead_stock_units(conn_l),
        "dead_stock_corrected": _kpis.dead_stock_units(conn_c),
        "floor_split":    _kpis.quality_floor_split(
                              conn_c, floor=QUALITY_FLOOR),
        "conjured_products": _kpis.conjured_products(conn_c),
        "breakeven_savings": _kpis.breakeven_savings_per_100(conn_c),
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
