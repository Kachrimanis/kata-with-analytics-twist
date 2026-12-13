import altair as alt
import pandas as pd
import streamlit as st
from datetime import datetime

from charts import CHART_HEIGHT
from theme import COLORS
from profile_data import RULE_INFO

_CAT_ORDER = ["Aged Brie", "Backstage Pass", "Conjured", "Normal"]

_GAP_RULE = "inv: no gap in date sequence"


def _fmt_date(iso_str):
    """'2026-09-18' -> '18 September'."""
    dt = datetime.strptime(str(iso_str), "%Y-%m-%d")
    return f"{dt.day} {dt.strftime('%B')}"


def render(data):
    comp_a = data.get("comparison_a")
    violations = data.get("profile_violations", [])
    decay = data.get("decay_chart")
    kpi1_legacy = data.get("kpi1_legacy", [])
    kpi1_corrected = data.get("kpi1_corrected", [])
    kpi3_legacy = data.get("kpi3_legacy", [])
    kpi3_corrected = data.get("kpi3_corrected", [])
    kpi4_legacy = data.get("kpi4_legacy", [])
    kpi4_corrected = data.get("kpi4_corrected", [])
    dead_legacy = data.get("dead_stock_legacy", 0)
    dead_corrected = data.get("dead_stock_corrected", 0)

    st.caption(
        "Four versions of the data: the **raw feed** we received, "
        "our **cleaned version** (errors fixed), "
        "a **clean run of the old system** (what the feed should have been), "
        "and the **corrected numbers** (with the Conjured 2x decay fix)."
    )

    # --- Section 1: Did the cleaning work? ---
    st.markdown("### 1. Did the cleaning work?")
    with st.container(border=True):
        if comp_a and comp_a.get("inventory_matched", 0) > 0:
            matched = comp_a["inventory_matched"]
            right_only = comp_a.get("inventory_right_only", 0)
            dates = comp_a.get("inventory_right_only_dates", [])
            date_str = ", ".join(_fmt_date(d) for d in dates) if dates else ""
            st.markdown(
                f"**{matched:,} rows match exactly.** Our cleaned version "
                f"gives exactly what the old system would have produced "
                f"without the data errors. That is the proof the cleaning "
                f"is right."
            )
            if right_only > 0:
                st.markdown(
                    f"**{right_only} rows are only in the clean run of the "
                    f"old system,** all on {date_str}. That day was a "
                    f"full-day outage in the raw feed. We left those rows "
                    f"out because filling them in would mean guessing."
                )
        else:
            st.markdown(
                "No cleaning comparison available. "
                "Data folders are missing. See the README for setup instructions."
            )

    # --- Section 2: What was wrong with the raw data? ---
    st.markdown("### 2. What was wrong with the raw data?")
    failed = []
    for rule, count, _example in violations:
        if count == 0:
            continue
        desc, fix = RULE_INFO.get(rule, (rule, "Reviewed"))
        if rule == _GAP_RULE and comp_a:
            gap_rows = comp_a.get("inventory_right_only", count)
            display_count = f"{gap_rows} (1 day)"
        else:
            display_count = count
        failed.append({"Issue": desc, "Rows": display_count, "Fix": fix})

    if failed:
        df = pd.DataFrame(failed)
        st.dataframe(
            df, hide_index=True,
            height=(len(failed) + 1) * 35 + 3,
        )
    else:
        st.markdown("No issues found in the raw data.")

    # --- Section 3: What did the old system get wrong? ---
    st.markdown("### 3. What did the old system get wrong?")
    left, right = st.columns(2)

    with left:
        if decay:
            item_name = decay.get("item_name", decay["item_id"])
            st.markdown(
                "**Conjured items lost quality at the normal speed, "
                "half the real speed**"
            )

            rows = []
            for r in decay["corrected"]:
                rows.append({
                    "day": pd.Timestamp(r["date"]).day,
                    "Quality": r["quality"],
                    "version": "Corrected",
                })
            for r in decay["legacy"]:
                rows.append({
                    "day": pd.Timestamp(r["date"]).day,
                    "Quality": r["quality"],
                    "version": "Old system",
                })
            df = pd.DataFrame(rows)

            chart = alt.Chart(df).mark_line(strokeWidth=2).encode(
                x=alt.X("day:Q", title="Day in September",
                         scale=alt.Scale(domain=[1, 30])),
                y=alt.Y("Quality:Q", title="Quality"),
                color=alt.Color(
                    "version:N",
                    scale=alt.Scale(
                        domain=["Corrected", "Old system"],
                        range=[COLORS["gold"], COLORS["old_engine"]],
                    ),
                    legend=alt.Legend(title=None),
                ),
                tooltip=[
                    alt.Tooltip("day:Q", title="Day"),
                    alt.Tooltip("version:N", title="Version"),
                    alt.Tooltip("Quality:Q", title="Quality"),
                ],
            )
            st.altair_chart(
                chart.properties(height=CHART_HEIGHT), width="stretch",
            )
            st.caption(f"One lot: {item_name}")

    with right:
        if kpi1_legacy and kpi1_corrected:
            import kpis as _kpis
            gb = _kpis.gold_back_per_100

            st.markdown("**Only Conjured numbers changed (gold back per 100 spent)**")
            table_rows = []
            for cat in _CAT_ORDER:
                old = next(
                    (r for r in kpi1_legacy if r["category"] == cat), None)
                new = next(
                    (r for r in kpi1_corrected if r["category"] == cat), None)
                if old and new:
                    table_rows.append({
                        "Category": cat,
                        "Old system": gb(old["profit_per_gold"]),
                        "Corrected": gb(new["profit_per_gold"]),
                    })
            if table_rows:
                df = pd.DataFrame(table_rows)
                st.dataframe(df, hide_index=True)

    # --- Section 4: How does the fix change the other measures? ---
    st.markdown(
        "### 4. How does the fix change the other measures?"
    )

    conj_k4_l = next(
        (r for r in kpi4_legacy if r["category"] == "Conjured"), None)
    conj_k4_c = next(
        (r for r in kpi4_corrected if r["category"] == "Conjured"), None)
    conj_k3_l = next(
        (r for r in kpi3_legacy if r["category"] == "Conjured"), None)
    conj_k3_c = next(
        (r for r in kpi3_corrected if r["category"] == "Conjured"), None)

    if conj_k4_l and conj_k4_c and conj_k3_l and conj_k3_c:
        import kpis as _kpis
        p100 = _kpis.per_100
        val_old = p100(conj_k4_l["value_change_per_gold"])
        val_new = p100(conj_k4_c["value_change_per_gold"])
        days_old = round(conj_k3_l["days_per_unit_sold"])
        days_new = round(conj_k3_c["days_per_unit_sold"])

        st.markdown(
            "The corrected numbers replay the same lots and the same "
            "customers with the right decay rule, so they show what "
            "September would have looked like."
        )
        st.markdown(
            f"With the correct decay, {dead_corrected:,} Conjured units "
            f"reached quality zero and never sold, up from "
            f"{dead_legacy:,} under the old system."
        )
        st.markdown(
            f"**Value lost since arrival.** The units that sold lost "
            f"{-val_old} of every 100 gold of their value on arrival "
            f"with the old system, {-val_new} now. "
            f"This only counts units that sold. "
            f"The worst units now reach quality zero before anyone buys "
            f"them, so they drop out and the ones left look better. "
            f"The loss did not go away, it moved to unsellable stock."
        )
        st.page_link(
            data["pages"]["measures"],
            label="The five measures",
            icon=":material/analytics:",
        )
        st.markdown(
            f"**Days of stock per sale** goes from {days_old} to "
            f"{days_new}. This is days of stock carried divided by "
            f"units sold. Fewer units sold, so each sale stands for "
            f"more days of stock. This one really gets worse."
        )


if "app_data" in st.session_state:
    render(st.session_state["app_data"])
