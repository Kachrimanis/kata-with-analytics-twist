import pandas as pd
import streamlit as st

from charts import bar_chart
from theme import QUALITY_FLOOR


def render(data):
    kpi1 = data.get("kpi1_corrected", [])
    kpi1_legacy = data.get("kpi1_legacy", [])
    kpi2 = data.get("kpi2_corrected", [])
    floor_split = data.get("floor_split")
    conj = next((r for r in kpi1 if r["category"] == "Conjured"), None)
    if conj is None:
        st.error("Data folders are missing. See the README for setup instructions.")
        return

    import kpis as _kpis
    gb = _kpis.gold_back_per_100

    conj_legacy = next((r for r in kpi1_legacy if r["category"] == "Conjured"), None)
    conj_obs = next((r for r in kpi2 if r["category"] == "Conjured"), None)

    be_savings = data.get("breakeven_savings")

    # Verdict
    with st.container(border=True):
        st.markdown(
            f"**Renew for one month on better terms.** "
            f"Ask for quality {QUALITY_FLOOR} or higher on arrival, "
            f"or about {be_savings} gold less per 100."
        )

    # Four key numbers
    c1, c2, c3, c4 = st.columns(4)

    val = gb(conj["profit_per_gold"])
    legacy_val = gb(conj_legacy["profit_per_gold"]) if conj_legacy else "?"

    with c1:
        st.metric(
            f"Per 100 gold (old system said {legacy_val})",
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
        if be_savings is not None:
            st.metric(
                "Price cut to break even",
                f"{be_savings} gold less",
                delta="Per 100 gold we pay today",
                delta_color="red",
                delta_arrow="off",
                border=True,
            )
        else:
            st.metric("Price cut to break even", "n/a", border=True)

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
        note_left, note_right = st.columns([3, 1])
        with note_left:
            st.markdown(
                "These numbers come from one month and 65 lots, "
                "all from one order bought in the first days of September."
            )
        with note_right:
            st.page_link(
                data["pages"]["trust"],
                label="Can we trust the data?",
                icon=":material/verified:",
            )


if "app_data" in st.session_state:
    render(st.session_state["app_data"])
