import altair as alt
import pandas as pd
import streamlit as st

from charts import CHART_HEIGHT, breakeven_hrule
from theme import COLORS, QUALITY_FLOOR


def render(data):
    lot_detail = data.get("lot_detail", [])
    conjured_products = data.get("conjured_products", [])

    if not lot_detail:
        st.error("Data not loaded. Run `gmake dashboard` to build the data folders.")
        return

    import kpis as _kpis
    gb = _kpis.gold_back_per_100

    st.markdown(
        "Which minimum quality should you ask the supplier for? "
        "Pick a minimum below and see how lots at or above it performed."
    )

    # Input and two summary cards - equal height
    col_input, col_above, col_below = st.columns([1, 1, 1])

    with col_input:
        floor = st.number_input(
            "Minimum quality",
            min_value=1, max_value=50, value=QUALITY_FLOOR, step=1,
        )

    floor_split = data.get("floor_split_fn")(floor)
    above = floor_split["at_or_above"]
    below = floor_split["below"]

    with col_above:
        gb_above = above["gold_back_per_100"]
        color = "green" if gb_above is not None and gb_above >= 100 else "red"
        val = f"{gb_above} gold back" if gb_above is not None else "no lots"
        delta = (f"{above['profitable_lots']} of {above['lots']} lots made money"
                 if above["lots"] > 0 else "no lots in this range")
        st.metric(
            f"At quality {floor}+", val,
            delta=delta, delta_color=color, delta_arrow="off", border=True,
        )

    with col_below:
        gb_below = below["gold_back_per_100"]
        color = "green" if gb_below is not None and gb_below >= 100 else "red"
        val = f"{gb_below} gold back" if gb_below is not None else "no lots"
        delta = (f"{below['profitable_lots']} of {below['lots']} lots made money"
                 if below["lots"] > 0 else "no lots in this range")
        st.metric(
            f"Below {floor}", val,
            delta=delta, delta_color=color, delta_arrow="off", border=True,
        )

    # Scatter chart (left) and per-product bar chart (right)
    df = pd.DataFrame(lot_detail)
    df["gold_back"] = df["profit_per_gold"].apply(gb)
    df["result"] = df["gold_back"].apply(lambda v: "profit" if v >= 100 else "loss")
    df["short_product"] = df["product"].str.replace("Conjured ", "", regex=False)

    q_min = int(df["initial_quality"].min())
    q_max = int(df["initial_quality"].max())
    x_domain = [q_min - 2, q_max + 2]

    col_scatter, col_products = st.columns([2, 1])

    with col_scatter:
        st.markdown(f"**Most lots below {floor} lost money**")

        scatter = alt.Chart(df).mark_circle(size=50, opacity=0.6).encode(
            x=alt.X("initial_quality:Q", title="Quality on arrival",
                    scale=alt.Scale(domain=x_domain, nice=False)),
            y=alt.Y("gold_back:Q", title="Gold back per 100 spent"),
            color=alt.Color(
                "result:N", legend=None,
                scale=alt.Scale(
                    domain=["profit", "loss"],
                    range=[COLORS["profit"], COLORS["loss"]],
                ),
            ),
            tooltip=[
                alt.Tooltip("short_product:N", title="Product"),
                alt.Tooltip("initial_quality:Q", title="Quality on arrival"),
                alt.Tooltip("gold_back:Q", title="Gold back per 100"),
            ],
        )

        be_line, be_label = breakeven_hrule()

        floor_df = pd.DataFrame({"x": [floor]})
        floor_line = alt.Chart(floor_df).mark_rule(
            strokeWidth=2, strokeDash=[6, 4],
        ).encode(x="x:Q", color=alt.value(COLORS["gold"]))
        floor_label = alt.Chart(floor_df).mark_text(
            align="left", dx=4, fontSize=10, baseline="top",
        ).encode(
            x="x:Q", y=alt.value(5),
            text=alt.value(f"minimum {floor}"),
            color=alt.value(COLORS["gold"]),
        )

        st.altair_chart(
            (scatter + be_line + be_label + floor_line + floor_label).properties(
                height=CHART_HEIGHT,
            ),
            width="stretch",
        )

    with col_products:
        if conjured_products:
            split_fn = data.get("floor_split_product_fn")
            st.markdown("**Same pattern for both products**")
            st.caption("Gold back per 100 (profitable / total lots)")
            rows = []
            for product in conjured_products:
                ps = split_fn(floor, product)
                short = product.replace("Conjured ", "")
                a = ps["at_or_above"]
                b = ps["below"]
                def _cell(s):
                    if s["lots"] == 0:
                        return "-"
                    return f"{s['gold_back_per_100']} ({s['profitable_lots']}/{s['lots']})"
                rows.append({
                    "Product": short,
                    f"{floor}+": _cell(a),
                    f"Below {floor}": _cell(b),
                })
            df_products = pd.DataFrame(rows)
            st.dataframe(df_products, hide_index=True, use_container_width=True)


if "app_data" in st.session_state:
    render(st.session_state["app_data"])
