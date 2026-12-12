import os
import streamlit as st

_GREEN = "#5b7f5b"
_RED = "#9b5d50"


def _row(rows, category="Conjured"):
    return next((r for r in rows if r.get("category") == category), None)


def _as_pct(value):
    """Ratio to percentage: -0.03 -> '-3.0%', 0.05 -> '5.0%'."""
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _as_pct_signed(value):
    """Like _as_pct but with explicit plus sign: 0.05 -> '+5.0%'."""
    if value is None:
        return "n/a"
    return f"{value * 100:+.1f}%"


def _profit_color(value):
    if value is None:
        return "inherit"
    return _GREEN if value >= 0 else _RED


def _metric_card(label, value_str, sub_text, color="inherit"):
    st.markdown(
        f"""
        <div style="border-top: 2px solid var(--primary-color); padding-top: 0.75rem;">
            <div style="font-size: 0.8rem; opacity: 0.55; margin-bottom: 0.25rem;">{label}</div>
            <div style="font-size: 1.5rem; font-weight: 600; margin-bottom: 0.25rem;
                        color: {color};">{value_str}</div>
            <div style="font-size: 0.8rem; opacity: 0.4;">{sub_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_verdict(profit, crossover):
    if crossover is not None:
        text = (
            f"The Conjured category returned <b>{_as_pct(profit)}</b> per gold invested "
            f"in September. Deliveries arriving at quality {crossover} or above were mostly profitable."
        )
    elif profit is not None and profit >= 0:
        text = (
            f"The Conjured category returned <b>{_as_pct(profit)}</b> per gold invested "
            f"in September."
        )
    elif profit is not None:
        text = (
            f"The Conjured category returned <b>{_as_pct(profit)}</b> per gold invested "
            f"in September. No quality level was consistently profitable."
        )
    else:
        text = "Awaiting data."

    st.markdown(
        f"""
        <div style="
            background: var(--secondary-background-color);
            padding: 1rem 1.25rem;
            border-radius: 6px;
        ">
            <span style="font-family: Georgia, serif; font-size: 1.05rem;">{text}</span>
        </div>
        <hr style="border: none; border-top: 1px solid rgba(128,128,128,0.2);
                    margin: 0.75rem 0 1.25rem 0;">
        """,
        unsafe_allow_html=True,
    )


def _render_metrics(c1, c1l, c2, c2l, breakeven_row, crossover):
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        p_c = c1["profit_per_gold"] if c1 else None
        p_l = c1l["profit_per_gold"] if c1l else None
        _metric_card(
            "Profit per gold",
            _as_pct(p_c),
            f"old engine: {_as_pct_signed(p_l)}" if p_l is not None else "",
            color=_profit_color(p_c),
        )

    with col2:
        obs_c = c2["obsolescence_per_gold"] if c2 else None
        obs_l = c2l["obsolescence_per_gold"] if c2l else None
        _metric_card(
            "Obsolescence per gold",
            _as_pct(obs_c),
            f"old engine: {_as_pct_signed(obs_l)}" if obs_l is not None else "",
        )

    with col3:
        if breakeven_row:
            be = breakeven_row.get("breakeven_unit_cost")
            ac = breakeven_row.get("actual_unit_cost")
            _metric_card(
                "Break-even cost",
                f"{be:.2f} gold" if be is not None else "n/a",
                f"actual cost: {ac:.2f} gold" if ac is not None else "",
            )
        else:
            _metric_card("Break-even cost", "n/a", "")

    with col4:
        if crossover is not None:
            _metric_card("Min quality to profit", str(crossover), "quality threshold")
        else:
            _metric_card("Min quality to profit", "-", "no bucket was profitable")


def render(data):
    c1 = _row(data.get("kpi1_corrected", []))
    c1l = _row(data.get("kpi1_legacy", []))
    c2 = _row(data.get("kpi2_corrected", []))
    c2l = _row(data.get("kpi2_legacy", []))
    breakeven_list = data.get("breakeven", [])
    breakeven_row = breakeven_list[0] if breakeven_list else None
    crossover = data.get("crossover_quality")

    if c1 is None:
        st.error("Data not loaded. Run `gmake dashboard` to build the data folders.")
        return

    st.caption(
        "Arcane Conjurers Guild supply contract (mana cakes, healing draughts). "
        "Reviewing September performance to inform the renewal decision."
    )

    profit = c1["profit_per_gold"]
    _render_verdict(profit, crossover)

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    memo_path = os.path.join(repo_root, "MEMO.md")
    if os.path.exists(memo_path):
        col_left, col_right = st.columns([1, 1])
        with col_left:
            _render_metrics(c1, c1l, c2, c2l, breakeven_row, crossover)
        with col_right:
            with open(memo_path) as f:
                st.markdown(f.read())
    else:
        _render_metrics(c1, c1l, c2, c2l, breakeven_row, crossover)

    st.markdown(
        '<hr style="border: none; border-top: 1px solid rgba(128,128,128,0.15);'
        ' margin: 1.5rem 0 1rem 0;">',
        unsafe_allow_html=True,
    )
    if crossover is not None:
        st.markdown(
            f"**The condition:** deliveries at quality **{crossover} or above** "
            f"were mostly profitable. Check individual shipments in the **Check a delivery** tab."
        )
    else:
        st.markdown("No quality level was consistently profitable in September.")
