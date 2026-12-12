import altair as alt
import pandas as pd
import streamlit as st

_GREEN = "#5b7f5b"
_RED = "#9b5d50"
_GREEN_BG = "rgba(91, 127, 91, 0.12)"
_RED_BG = "rgba(155, 93, 80, 0.12)"
_GOLD = "#C9A227"


def _result_box(text, bg):
    st.markdown(
        f'<div style="padding: 0.6rem 1rem; background: {bg}; '
        f'border-radius: 4px; font-size: 0.9rem; margin-top: 1.6rem;">{text}</div>',
        unsafe_allow_html=True,
    )


def _render_chart(lots, quality, crossover):
    if not lots:
        return

    st.markdown(
        f'<p style="font-size: 0.8rem; opacity: 0.6; margin: 0 0 0.5rem 0;">'
        f'Each dot is one September delivery. '
        f'<span style="color:{_GREEN};">Green</span> made money, '
        f'<span style="color:{_RED};">red</span> lost money. '
        f'Dashed line marks the selected quality.</p>',
        unsafe_allow_html=True,
    )

    df = pd.DataFrame(lots)
    x_min = 25

    scatter = (
        alt.Chart(df)
        .mark_circle(size=60, opacity=0.7)
        .encode(
            x=alt.X("initial_quality:Q", title="Initial quality",
                     scale=alt.Scale(domain=[x_min, 50])),
            y=alt.Y("profit_per_gold:Q", title="Profit per gold"),
            color=alt.condition(
                alt.datum.profit_per_gold >= 0,
                alt.value(_GREEN),
                alt.value(_RED),
            ),
            tooltip=[
                alt.Tooltip("initial_quality:Q", title="Quality"),
                alt.Tooltip("profit_per_gold:Q", title="Profit/gold", format="+.3f"),
            ],
        )
    )

    zero = (
        alt.Chart(pd.DataFrame({"y": [0]}))
        .mark_rule(color="gray", opacity=0.3)
        .encode(y="y:Q")
    )

    input_line = (
        alt.Chart(pd.DataFrame({"x": [quality]}))
        .mark_rule(color=_GOLD, strokeDash=[6, 4], strokeWidth=2)
        .encode(x="x:Q")
    )

    chart = scatter + zero + input_line

    if crossover is not None:
        crossover_line = (
            alt.Chart(pd.DataFrame({"x": [crossover]}))
            .mark_rule(color=_GOLD, strokeWidth=1, opacity=0.6)
            .encode(x="x:Q")
        )
        chart = chart + crossover_line

    st.altair_chart(chart, use_container_width=True)


def render(data):
    crossover = data.get("crossover_quality")
    kpi5 = data.get("kpi5", [])
    lots = data.get("lot_detail", [])

    st.caption(
        "Each delivery is one batch from the Arcane Conjurers Guild, "
        "with its own quality measured on arrival. "
        "Counts below are September deliveries in that quality range."
    )

    if crossover is not None:
        st.markdown(
            f"Deliveries arriving at quality **{crossover} or above** "
            f"were mostly profitable in September."
        )

    left, right = st.columns([1, 2])

    with left:
        quality = st.number_input(
            "Initial quality of arriving delivery",
            min_value=1,
            max_value=50,
            value=crossover if crossover is not None else 25,
            step=1,
        )

    if not kpi5:
        with right:
            _result_box("No September data available.", "rgba(128,128,128,0.1)")
        return

    bucket = next(
        (b for b in kpi5 if b["quality_min"] <= quality <= b["quality_max"]),
        None,
    )

    with right:
        if bucket is None:
            _result_box(
                "No deliveries in this quality range were received in September.",
                "rgba(128,128,128,0.1)",
            )
        else:
            ppg = bucket.get("profit_per_gold")
            q_min = bucket["quality_min"]
            q_max = bucket["quality_max"]

            bucket_lots = [
                l for l in lots
                if q_min <= l.get("initial_quality", 0) <= q_max
            ]
            n = len(bucket_lots)
            n_profit = sum(
                1 for l in bucket_lots
                if l.get("profit_per_gold") is not None and l["profit_per_gold"] >= 0
            )
            n_loss = n - n_profit

            if ppg is not None and n > 0:
                brought_back = round(100 * (1 + ppg))
                bg = _GREEN_BG if ppg >= 0 else _RED_BG
                _result_box(
                    f"{n} deliveries arrived at quality {q_min}-{q_max} in September: "
                    f"{n_profit} made money, {n_loss} lost money. "
                    f"On average, 100 gold spent brought back {brought_back} gold.",
                    bg,
                )
            elif n > 0:
                _result_box(
                    f"{n} deliveries at quality {q_min}-{q_max}, no profit data.",
                    "rgba(128,128,128,0.1)",
                )
            else:
                _result_box(
                    "No deliveries in this quality range were received in September.",
                    "rgba(128,128,128,0.1)",
                )

    _render_chart(lots, quality, crossover)
