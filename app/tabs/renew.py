import pandas as pd
import streamlit as st

from charts import bar_chart
from theme import QUALITY_FLOOR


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
            f"**Renew for one month**, only if every delivery "
            f"arrives at quality {QUALITY_FLOOR} or higher."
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
            bar_chart(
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
            bar_chart(
                df, "category", "gold_back",
                "Conjured is just below break-even, other categories for comparison",
                color_field="clr",
            )

    # Trust note
    with st.container(border=True):
        st.markdown(
            "These numbers come from one month and 65 lots."
        )
        st.page_link(
            data["pages"]["trust"],
            label="Can we trust the data?",
            icon=":material/verified:",
        )


if "app_data" in st.session_state:
    render(st.session_state["app_data"])
