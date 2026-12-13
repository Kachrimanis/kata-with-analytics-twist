import altair as alt
import pandas as pd
import streamlit as st

from charts import bar_chart, BAR_SIZE, CHART_HEIGHT, breakeven_rule
from theme import COLORS, QUALITY_FLOOR

_CAT_ORDER = ["Aged Brie", "Backstage Pass", "Conjured", "Normal"]


def _cat_df(rows, value_col, unit_fn=None):
    """Build a DataFrame with four non-Legendary categories."""
    result = []
    for cat in _CAT_ORDER:
        r = next((r for r in rows if r["category"] == cat), None)
        if r is None:
            continue
        val = r[value_col]
        if unit_fn is not None:
            val = unit_fn(val)
        result.append({
            "category": cat,
            "value": val,
            "clr": "gold" if cat == "Conjured" else "old_engine",
        })
    return pd.DataFrame(result)


def _plain_bar(df, title, x_title, tooltip_title="Category",
               tooltip_value_title="Value", fmt=".0f"):
    """Horizontal bar with value labels, Conjured in gold, rest grey."""
    st.markdown(f"**{title}**")

    bars = alt.Chart(df).mark_bar(size=BAR_SIZE).encode(
        y=alt.Y("category:N", sort=None, title=None),
        x=alt.X("value:Q", title=x_title,
                 scale=alt.Scale(nice=True)),
        color=alt.Color(
            "clr:N", legend=None,
            scale=alt.Scale(
                domain=list(df["clr"].unique()),
                range=[COLORS.get(v, COLORS["old_engine"])
                       for v in df["clr"].unique()],
            ),
        ),
        tooltip=[
            alt.Tooltip("category:N", title=tooltip_title),
            alt.Tooltip("value:Q", title=tooltip_value_title, format=fmt),
        ],
    )

    labels = alt.Chart(df).mark_text(
        align="left", dx=4, fontSize=12, fontWeight="bold",
    ).encode(
        y=alt.Y("category:N", sort=None),
        x=alt.X("value:Q"),
        text=alt.Text("value:Q", format=fmt),
        color=alt.value("currentColor"),
    )

    st.altair_chart(
        alt.layer(bars, labels).properties(height=CHART_HEIGHT),
        width="stretch",
    )


def _diverging_bar(df, title, x_title, tooltip_value_title="Value", fmt="+.0f"):
    """Horizontal bar centered at zero, Conjured in gold, rest grey."""
    st.markdown(f"**{title}**")

    bars = alt.Chart(df).mark_bar(size=BAR_SIZE).encode(
        y=alt.Y("category:N", sort=None, title=None),
        x=alt.X("value:Q", title=x_title),
        color=alt.Color(
            "clr:N", legend=None,
            scale=alt.Scale(
                domain=list(df["clr"].unique()),
                range=[COLORS.get(v, COLORS["old_engine"])
                       for v in df["clr"].unique()],
            ),
        ),
        tooltip=[
            alt.Tooltip("category:N", title="Category"),
            alt.Tooltip("value:Q", title=tooltip_value_title, format=fmt),
        ],
    )

    labels = alt.Chart(df).mark_text(
        align="left", dx=4, fontSize=12, fontWeight="bold",
    ).encode(
        y=alt.Y("category:N", sort=None),
        x=alt.X("value:Q"),
        text=alt.Text("value:Q", format=fmt),
        color=alt.value("currentColor"),
    )

    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(
        color="currentColor", opacity=0.3,
    ).encode(x="x:Q")

    st.altair_chart(
        alt.layer(bars, labels, zero).properties(height=CHART_HEIGHT),
        width="stretch",
    )


def _round_days(val):
    """Round days to whole number."""
    if val is None:
        return None
    return round(val)


def render(data):
    if not data.get("kpi1_corrected"):
        st.error("Data not loaded. Run `gmake dashboard` to build the data folders.")
        return

    import kpis as _kpis
    gb = _kpis.gold_back_per_100
    p100 = _kpis.per_100

    kpi1 = data["kpi1_corrected"]
    kpi2 = data["kpi2_corrected"]
    kpi3 = data["kpi3_corrected"]
    kpi4 = data["kpi4_corrected"]

    # Sulfuras summary + color note
    sulf_k1 = next((r for r in kpi1 if r["category"] == "Legendary"), None)
    sulf_k3 = next((r for r in kpi3 if r["category"] == "Legendary"), None)
    sulf_days = round(sulf_k3["days_per_unit_sold"])
    st.caption(
        f"Sulfuras is left out of the charts: it never loses quality and almost "
        f"never sells. Its numbers: {gb(sulf_k1['profit_per_gold'])} gold back "
        f"per 100, {sulf_days} days of stock per sale, "
        f"no value change. Conjured is shown in gold, the other categories in grey."
    )

    # --- Section 1: Gold back per 100 spent ---
    st.markdown("### 1. Gold back per 100 spent")
    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            "How much came back for every 100 gold invested, after sales and "
            "write-offs. This is the bottom line for each category."
        )
        st.caption("Tells what happened (lagging)")
    with right:
        df = _cat_df(kpi1, "profit_per_gold", gb)
        bar_chart(
            df, "category", "value",
            "Aged Brie returned the most, Normal lost the most",
            color_field="clr",
        )

    # --- Section 2: Unsellable stock ---
    st.markdown("### 2. Unsellable stock")
    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            "How much of every 100 gold invested ended up as dead stock "
            "(quality reached zero before selling). "
            "Unsold stock that was still sellable at month end was close to "
            "zero everywhere."
        )
        st.caption("Tells what happened (lagging)")
    with right:
        df = _cat_df(kpi2, "obsolescence_per_gold", p100)
        _plain_bar(
            df,
            "Conjured had the most dead stock, Aged Brie had none",
            x_title="Unsellable per 100 gold invested",
            tooltip_value_title="Unsellable per 100",
        )

    # --- Section 3: Days of stock per sale ---
    st.markdown("### 3. Days of stock per sale")
    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            "For every unit sold, how many days of stock we carried. "
            "For Aged Brie and Backstage Pass, more days can mean more value "
            "gained (quality improves with age or as the concert approaches). "
            "For Conjured and Normal, more days means more value lost."
        )
        st.caption("Tells what happened (lagging)")
    with right:
        df = _cat_df(kpi3, "days_per_unit_sold", _round_days)
        _plain_bar(
            df,
            "Normal carried the most stock per sale, Aged Brie the least",
            x_title="Days of stock per sale",
            tooltip_value_title="Days of stock per sale",
        )

    # --- Section 4: Value gained or lost since arrival ---
    st.markdown("### 4. Value gained or lost since arrival")
    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            "Did items sell for more or less than they were worth on day one? "
            "Aged Brie and Backstage Pass gained value while aging. "
            "Conjured and Normal lost value to decay. "
            "This only counts units that sold; "
            "units that went bad show up in measure 2."
        )
        st.caption("Tells what happened (lagging)")
    with right:
        df = _cat_df(kpi4, "value_change_per_gold", p100)
        _diverging_bar(
            df,
            "Aged Brie gained the most, Conjured lost the most",
            x_title="Gained or lost per 100 compared to day-one value",
            tooltip_value_title="Per 100 vs day-one value",
        )

    # --- Section 5: Quality on arrival ---
    st.markdown("### 5. Quality on arrival")
    st.markdown(
        "The only measure you can check before buying. "
        f"On average, Conjured lots arriving at quality {QUALITY_FLOOR} or above "
        f"made money, and below {QUALITY_FLOOR} they lost it. "
        "For categories like Aged Brie, where quality goes up with time, "
        "the same threshold would not apply."
    )
    st.page_link(
        data["pages"]["quality"],
        label="What quality to ask for?",
        icon=":material/tune:",
    )
    st.caption("Helps decide before the next delivery (leading)")


if "app_data" in st.session_state:
    render(st.session_state["app_data"])
