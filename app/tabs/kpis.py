import altair as alt
import pandas as pd
import streamlit as st

_GREEN = "#5b7f5b"
_RED = "#9b5d50"
_GOLD = "#C9A227"
_GRAY = "#888888"
_CAT_ORDER = ["Aged Brie", "Backstage Pass", "Conjured", "Normal"]


def _merge(corrected, legacy, value_col):
    """Merge corrected and legacy KPI rows into one DataFrame, excluding Legendary."""
    c = {r["category"]: r.get(value_col) for r in corrected
         if r["category"] != "Legendary"}
    l = {r["category"]: r.get(value_col) for r in legacy
         if r["category"] != "Legendary"}
    rows = []
    for cat in _CAT_ORDER:
        if cat in c or cat in l:
            rows.append({
                "category": cat,
                "corrected": c.get(cat),
                "legacy": l.get(cat),
            })
    return pd.DataFrame(rows)


def _pick(corrected, legacy, use_corrected):
    rows = corrected if use_corrected else legacy
    return [r for r in rows if r.get("category") != "Legendary"]


def _to_df(rows, cols):
    """Convert list of dicts to DataFrame with selected columns."""
    data = [{c: r.get(c) for c in cols} for r in rows]
    return pd.DataFrame(data)


def _fmt_pct(v):
    if v is None:
        return "n/a"
    return f"{v * 100:+.1f}%"


def _fmt_pct_unsigned(v):
    if v is None:
        return "n/a"
    return f"{v * 100:.1f}%"


def _fmt_days(v):
    if v is None:
        return "n/a"
    return f"{v:.1f} days"


def _chart_height(n_cats):
    return max(180, n_cats * 50)


def _render_kpi1(data):
    """Dumbbell chart: profit per gold, both engines always visible."""
    st.markdown("**Which categories made money?**")

    df = _merge(data["kpi1_corrected"], data["kpi1_legacy"], "profit_per_gold")
    if df.empty:
        return

    chart_h = _chart_height(len(df))

    long = pd.melt(df, id_vars=["category"], value_vars=["corrected", "legacy"],
                    var_name="engine", value_name="profit_per_gold")
    long = long.dropna(subset=["profit_per_gold"])

    lines = alt.Chart(df).mark_rule(color=_GRAY, opacity=0.5).encode(
        y=alt.Y("category:N", sort=_CAT_ORDER, title=None),
        x="legacy:Q",
        x2="corrected:Q",
    )

    points = alt.Chart(long).mark_circle(size=80).encode(
        y=alt.Y("category:N", sort=_CAT_ORDER, title=None),
        x=alt.X("profit_per_gold:Q", title="Profit per gold"),
        color=alt.Color("engine:N",
                        scale=alt.Scale(domain=["corrected", "legacy"],
                                        range=[_GOLD, _GRAY]),
                        legend=alt.Legend(title="Engine")),
        tooltip=[
            alt.Tooltip("category:N"),
            alt.Tooltip("engine:N"),
            alt.Tooltip("profit_per_gold:Q", format="+.3f"),
        ],
    )

    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(
        color="gray", opacity=0.3
    ).encode(x="x:Q")

    st.altair_chart(
        (lines + points + zero).properties(height=chart_h),
        use_container_width=True,
    )
    st.caption("Revenue minus costs, normalized by capital deployed. "
               "Gold dot = corrected engine, grey dot = old engine.")

    display = df.copy()
    display["corrected"] = display["corrected"].map(_fmt_pct)
    display["legacy"] = display["legacy"].map(_fmt_pct)
    display.columns = ["Category", "Corrected", "Old engine"]
    st.dataframe(display, use_container_width=True, hide_index=True)


def _render_kpi2(data, use_corrected):
    """Stacked horizontal bar: obsolescence and excess per gold."""
    st.markdown("**Where did the money go?**")

    rows = _pick(data["kpi2_corrected"], data["kpi2_legacy"], use_corrected)
    if not rows:
        return

    chart_h = _chart_height(len(rows))

    records = []
    for r in rows:
        cat = r["category"]
        records.append({"category": cat, "type": "Obsolescence",
                        "per_gold": r.get("obsolescence_per_gold") or 0})
        records.append({"category": cat, "type": "Excess",
                        "per_gold": r.get("excess_per_gold") or 0})
    df = pd.DataFrame(records)

    chart = alt.Chart(df).mark_bar().encode(
        y=alt.Y("category:N", sort=_CAT_ORDER, title=None),
        x=alt.X("per_gold:Q", title="Per gold invested"),
        color=alt.Color("type:N",
                        scale=alt.Scale(domain=["Obsolescence", "Excess"],
                                        range=[_RED, _GOLD]),
                        legend=alt.Legend(title=None)),
        tooltip=[
            alt.Tooltip("category:N"),
            alt.Tooltip("type:N"),
            alt.Tooltip("per_gold:Q", format=".3f"),
        ],
    )
    st.altair_chart(
        chart.properties(height=chart_h),
        use_container_width=True,
    )
    st.caption("Cost of unsold stock: obsolete (quality 0, permanent loss) "
               "vs excess (quality > 0, still sellable).")

    table = _to_df(rows, ["category", "obsolescence_per_gold", "excess_per_gold"])
    table["obsolescence_per_gold"] = table["obsolescence_per_gold"].map(_fmt_pct_unsigned)
    table["excess_per_gold"] = table["excess_per_gold"].map(_fmt_pct_unsigned)
    table.columns = ["Category", "Obsolescence/gold", "Excess/gold"]
    st.dataframe(table, use_container_width=True, hide_index=True)


def _render_kpi3(data, use_corrected):
    """Horizontal bar: days of sellable inventory per unit sold."""
    st.markdown("**How long did stock sit?**")

    rows = _pick(data["kpi3_corrected"], data["kpi3_legacy"], use_corrected)
    if not rows:
        return

    df = _to_df(rows, ["category", "days_per_unit_sold"])
    df = df.dropna(subset=["days_per_unit_sold"])
    chart_h = _chart_height(len(df))

    chart = alt.Chart(df).mark_bar(color=_GOLD).encode(
        y=alt.Y("category:N", sort=_CAT_ORDER, title=None),
        x=alt.X("days_per_unit_sold:Q", title="Days per unit sold"),
        tooltip=[
            alt.Tooltip("category:N"),
            alt.Tooltip("days_per_unit_sold:Q", format=".1f"),
        ],
    )
    st.altair_chart(
        chart.properties(height=chart_h),
        use_container_width=True,
    )
    st.caption("How long inventory sat before selling. "
               "For Aged Brie, more days means more value gained, not lost.")

    table = df.copy()
    table["days_per_unit_sold"] = table["days_per_unit_sold"].map(_fmt_days)
    table.columns = ["Category", "Days/unit sold"]
    st.dataframe(table, use_container_width=True, hide_index=True)


def _render_kpi4(data, use_corrected):
    """Diverging bar: value change per gold, centered at zero."""
    st.markdown("**Did aging help or hurt?**")

    rows = _pick(data["kpi4_corrected"], data["kpi4_legacy"], use_corrected)
    if not rows:
        return

    df = _to_df(rows, ["category", "value_change_per_gold"])
    df = df.dropna(subset=["value_change_per_gold"])
    chart_h = _chart_height(len(df))

    chart = alt.Chart(df).mark_bar().encode(
        y=alt.Y("category:N", sort=_CAT_ORDER, title=None),
        x=alt.X("value_change_per_gold:Q", title="Value change per gold"),
        color=alt.condition(
            alt.datum.value_change_per_gold >= 0,
            alt.value(_GREEN),
            alt.value(_RED),
        ),
        tooltip=[
            alt.Tooltip("category:N"),
            alt.Tooltip("value_change_per_gold:Q", format="+.3f"),
        ],
    )

    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(
        color="gray", opacity=0.3
    ).encode(x="x:Q")

    st.altair_chart(
        (chart + zero).properties(height=chart_h),
        use_container_width=True,
    )
    st.caption("Revenue gained or lost compared to selling at arrival price. "
               "Positive = value gained while aging (Aged Brie, Backstage Pass). "
               "Negative = value lost to quality decay.")

    table = df.copy()
    table["value_change_per_gold"] = table["value_change_per_gold"].map(_fmt_pct)
    table.columns = ["Category", "Value change/gold"]
    st.dataframe(table, use_container_width=True, hide_index=True)


def render(data):
    if not data.get("kpi1_corrected"):
        st.error("Data not loaded. Run `gmake dashboard` to build the data folders.")
        return

    st.caption(
        "Sulfuras (Legendary) is excluded: fixed quality, no decay, not comparable. "
        "The first chart always shows both engines. "
        "The rest follow the toggle below."
    )

    use_corrected = st.toggle("Show corrected engine", value=True)

    _render_kpi1(data)

    st.markdown(
        '<hr style="border: none; border-top: 1px solid rgba(128,128,128,0.15); '
        'margin: 1rem 0;">',
        unsafe_allow_html=True,
    )
    _render_kpi2(data, use_corrected)

    st.markdown(
        '<hr style="border: none; border-top: 1px solid rgba(128,128,128,0.15); '
        'margin: 1rem 0;">',
        unsafe_allow_html=True,
    )
    _render_kpi3(data, use_corrected)

    st.markdown(
        '<hr style="border: none; border-top: 1px solid rgba(128,128,128,0.15); '
        'margin: 1rem 0;">',
        unsafe_allow_html=True,
    )
    _render_kpi4(data, use_corrected)
