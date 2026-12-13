import altair as alt
import pandas as pd
import streamlit as st

from theme import COLORS, QUALITY_FLOOR

_CHART_HEIGHT = 280
_BAR_SIZE = 26
_X_DOMAIN = [0, 200]


def _bar_chart(df, y_field, x_field, title, color_field, label_col=None):
    """Horizontal bar chart with break-even line at 100 and value labels."""
    st.markdown(f"**{title}**")

    bars = alt.Chart(df).mark_bar(size=_BAR_SIZE).encode(
        y=alt.Y(f"{y_field}:N", sort=None, title=None),
        x=alt.X(f"{x_field}:Q", title="Gold back per 100 spent",
                scale=alt.Scale(domain=_X_DOMAIN, nice=False)),
        color=alt.Color(
            f"{color_field}:N", legend=None,
            scale=alt.Scale(
                domain=list(df[color_field].unique()),
                range=[COLORS.get(v, COLORS["old_engine"])
                       for v in df[color_field].unique()],
            ),
        ),
        tooltip=[
            alt.Tooltip(f"{y_field}:N", title="Category"),
            alt.Tooltip(f"{x_field}:Q", title="Gold back per 100", format=".0f"),
        ],
    )

    text_field = label_col if label_col else f"{x_field}:Q"
    fmt = None if label_col else ".0f"
    encode_text = alt.Text(text_field, format=fmt) if fmt else alt.Text(text_field)
    value_labels = alt.Chart(df).mark_text(
        align="left", dx=4, fontSize=12, fontWeight="bold",
    ).encode(
        y=alt.Y(f"{y_field}:N", sort=None),
        x=alt.X(f"{x_field}:Q"),
        text=encode_text,
        color=alt.value("currentColor"),
    )

    ref_df = pd.DataFrame({"x": [100], "label": ["break-even"]})
    ref_line = alt.Chart(ref_df).mark_rule(
        strokeWidth=1.5, strokeDash=[6, 3],
    ).encode(x="x:Q", color=alt.value("currentColor"), opacity=alt.value(0.4))
    ref_label = alt.Chart(ref_df).mark_text(
        align="left", dx=3, fontSize=10,
        baseline="bottom",
    ).encode(
        x="x:Q", y=alt.value(5), text="label:N",
        color=alt.value("currentColor"), opacity=alt.value(0.5),
    )

    st.altair_chart(
        (bars + value_labels + ref_line + ref_label).properties(
            height=_CHART_HEIGHT,
        ),
        width="stretch",
    )


def render(data):
    kpi1 = data.get("kpi1_corrected", [])
    kpi1_legacy = data.get("kpi1_legacy", [])
    kpi2 = data.get("kpi2_corrected", [])
    floor_split = data.get("floor_split")
    breakeven_list = data.get("breakeven", [])

    conj = next((r for r in kpi1 if r["category"] == "Conjured"), None)
    if conj is None:
        st.error("Data not loaded. Run `gmake dashboard` to build the data folders.")
        return

    import kpis as _kpis
    gb = _kpis.gold_back_per_100

    conj_legacy = next((r for r in kpi1_legacy if r["category"] == "Conjured"), None)
    conj_obs = next((r for r in kpi2 if r["category"] == "Conjured"), None)
    be_row = breakeven_list[0] if breakeven_list else None

    # Verdict
    with st.container(border=True):
        st.markdown(
            f":green[**Renew for one month**, only if every delivery "
            f"arrives at quality {QUALITY_FLOOR} or higher.]"
        )

    # Four key numbers
    c1, c2, c3, c4 = st.columns(4)

    val = gb(conj["profit_per_gold"])
    legacy_val = gb(conj_legacy["profit_per_gold"]) if conj_legacy else "?"

    with c1:
        st.metric(
            f"Per 100 gold (old reports: {legacy_val})",
            f"{val} gold back",
            delta=f"Lost {100 - val} per 100 spent",
            delta_color="red",
            delta_arrow="off",
            border=True,
        )

    with c2:
        obs = _kpis.per_100(conj_obs["obsolescence_per_gold"]) if conj_obs else "?"
        st.metric(
            "Unsellable stock", f"{obs} of 100 gold",
            delta="Reached quality 0 before selling",
            delta_color="red",
            delta_arrow="off",
            border=True,
        )

    with c3:
        if floor_split:
            above = floor_split["at_or_above"]
            st.metric(
                f"At quality {QUALITY_FLOOR}+",
                f"{above['gold_back_per_100']} gold back",
                delta=f"{above['profitable_lots']} of {above['lots']} lots made money",
                delta_color="green",
                delta_arrow="off",
                border=True,
            )
        else:
            st.metric(f"At quality {QUALITY_FLOOR}+", "n/a", border=True)

    with c4:
        if be_row:
            st.metric(
                "Break-even price",
                f"{be_row['breakeven_unit_cost']:.2f} gold/unit",
                delta=f"We pay {be_row['actual_unit_cost']:.2f} today",
                delta_color="red",
                delta_arrow="off",
                border=True,
            )
        else:
            st.metric("Break-even price", "n/a", border=True)

    # Space before charts
    st.markdown("")

    # Two charts side by side
    left, right = st.columns(2)

    with left:
        if floor_split:
            above = floor_split["at_or_above"]
            below = floor_split["below"]
            df = pd.DataFrame([
                {"group": f"Quality {QUALITY_FLOOR}+",
                 "gold_back": above["gold_back_per_100"],
                 "clr": "profit",
                 "label": (f"{above['gold_back_per_100']} "
                           f"({above['profitable_lots']}/{above['lots']} "
                           f"profitable)")},
                {"group": f"Below {QUALITY_FLOOR}",
                 "gold_back": below["gold_back_per_100"],
                 "clr": "loss",
                 "label": (f"{below['gold_back_per_100']} "
                           f"({below['profitable_lots']}/{below['lots']} "
                           f"profitable)")},
            ])
            _bar_chart(
                df, "group", "gold_back",
                (f"On average, deliveries at {QUALITY_FLOOR} or higher "
                 f"made money and below {QUALITY_FLOOR} lost it"),
                color_field="clr",
                label_col="label:N",
            )

    with right:
        cats = [r for r in kpi1 if r["category"] != "Legendary"]
        if cats:
            cat_order = ["Aged Brie", "Backstage Pass", "Conjured", "Normal"]
            rows = []
            for cat in cat_order:
                r = next((r for r in cats if r["category"] == cat), None)
                if r:
                    rows.append({
                        "category": cat,
                        "gold_back": gb(r["profit_per_gold"]),
                        "clr": "gold" if cat == "Conjured" else "old_engine",
                    })
            df = pd.DataFrame(rows)
            _bar_chart(
                df, "category", "gold_back",
                "Conjured is just below break-even, other categories for comparison",
                color_field="clr",
            )

    # Trust note
    with st.container(border=True):
        st.markdown(
            "These numbers come from one month and 65 lots. "
            "See the **How we checked the numbers** tab for how the data was checked."
        )
