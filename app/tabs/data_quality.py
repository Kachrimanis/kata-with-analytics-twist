import altair as alt
import pandas as pd
import streamlit as st

_GREEN = "#5b7f5b"
_RED = "#9b5d50"
_GOLD = "#C9A227"

# Map technical rule names to plain-English descriptions and how we fixed them.
_ISSUE_MAP = {
    "items: no duplicate item_id":
        ("Duplicate items in the catalog", "Removed duplicate rows"),
    "items: category is canonical":
        ("Misspelled category names", "Corrected spelling"),
    "items: units_purchased >= 1":
        ("Items with zero or negative units purchased", "Flagged for review"),
    "items: initial_quality in [0,50] for non-Legendary":
        ("Quality above 50 on non-Legendary items", "Capped at 50"),
    "items: initial_quality = 80 for Legendary":
        ("Legendary item quality was not 80", "Set to 80"),
    "items: base_price > 0":
        ("Items with zero or negative base price", "Flagged for review"),
    "items: unit_cost > 0":
        ("Items with zero or negative unit cost", "Flagged for review"),
    "items: unit_cost < base_price":
        ("Unit cost higher than base price", "Flagged for review"),
    "inv: no duplicate (item_id, date)":
        ("Duplicate daily inventory rows", "Removed duplicates"),
    "inv: item_id exists in items":
        ("Inventory rows for unknown items", "Removed orphan rows"),
    "inv: each item appears on every date present in the file":
        ("Items missing on some dates", "Filled from neighboring days"),
    "inv: no gap in date sequence":
        ("Missing dates in the feed (day 18 outage)", "Interpolated from neighbors"),
    "inv: quality in [0,50] for non-Legendary":
        ("Daily quality above 50 on non-Legendary items", "Capped at 50"),
    "inv: quality = 80 for Legendary":
        ("Legendary daily quality was not 80", "Set to 80"),
    "inv: quality is not null":
        ("Missing quality values", "Interpolated from neighboring days"),
    "inv: sell_in is not null":
        ("Missing sell-in values", "Interpolated from neighboring days"),
    "inv: unit_price is not null":
        ("Missing unit prices", "Recalculated from quality and base price"),
    "inv: units_on_hand >= 0":
        ("Negative stock counts", "Set to zero"),
    "inv: unit_price = round(base_price*quality/50,2) for non-Legendary":
        ("Unit price does not match quality formula", "Recalculated"),
    "inv: unit_price = base_price for Legendary":
        ("Legendary price does not match base price", "Set to base price"),
    "inv: category is canonical":
        ("Misspelled category in daily inventory", "Corrected spelling"),
    "inv: quality=0 items have no sales that day":
        ("Sales recorded on days when quality was zero", "Flagged for review"),
    "inv: units_on_hand = prev_day_on_hand - units_sold (consecutive days only)":
        ("Stock count does not match previous day minus sales", "Recalculated"),
    "sales: no duplicate sale_id":
        ("Duplicate sale row", "Removed duplicate"),
    "sales: item_id exists in items":
        ("Sales for unknown items", "Removed orphan rows"),
    "sales: units >= 1":
        ("Sales with zero or negative units", "Flagged for review"),
    "sales: revenue = round(units * unit_price, 2)":
        ("Revenue does not match units times price", "Recalculated"),
}


def _hr():
    st.markdown(
        '<hr style="border: none; border-top: 1px solid rgba(128,128,128,0.15); '
        'margin: 1rem 0;">',
        unsafe_allow_html=True,
    )


def _render_comparison_a(comp):
    """Show that non-Conjured rows match exactly between corrected and legacy-clean."""
    if comp is None:
        return

    inv_matched = comp["inventory_matched"]
    inv_diff = comp["inventory_differing"]
    cats = comp.get("inventory_categories", [])
    conjured_only = len(cats) == 1 and cats[0][0] == "Conjured"

    if conjured_only or inv_diff == 0:
        st.markdown(
            f'<div style="padding: 0.6rem 1rem; '
            f'background: rgba(91, 127, 91, 0.12); '
            f'border-radius: 4px; font-size: 0.9rem;">'
            f'After cleaning, <b>{inv_matched:,}</b> inventory rows match the '
            f'old engine data exactly. '
            f'The only differences are in Conjured ({inv_diff:,} rows), '
            f'caused by the engine fix.'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        cat_str = ", ".join(f"{c} ({n})" for c, n in cats)
        st.warning(
            f"{inv_matched:,} inventory rows match. "
            f"{inv_diff:,} rows differ across: {cat_str}."
        )


def _render_comparison_b(comp):
    """Show the Conjured-specific engine differences."""
    if comp is None:
        return

    st.markdown("**What changed with the engine fix?**")

    inv = comp["inventory_differing"]
    s_lost = comp["sales_legacy_only"]
    s_gained = comp["sales_corrected_only"]
    s_diff = comp["sales_value_diff"]

    rows = [
        ("Inventory rows with different values (all Conjured)", inv),
        ("Sales in old engine only (lost under corrected engine)", s_lost),
        ("Sales in corrected engine only (gained)", s_gained),
        ("Sales with different price or quantity", s_diff),
    ]
    df = pd.DataFrame(rows, columns=["Difference", "Rows"])
    st.dataframe(df, use_container_width=True, hide_index=True)

    cats = comp.get("inventory_categories", [])
    if cats:
        cat_names = [c for c, _ in cats]
        if len(cat_names) == 1 and cat_names[0] == "Conjured":
            st.caption("All inventory differences are in the Conjured category only.")
        else:
            cat_str = ", ".join(f"{c} ({n})" for c, n in cats)
            st.caption(f"Inventory differences by category: {cat_str}.")


def _render_decay(decay):
    """Line chart: quality per day for one Conjured lot, both engines."""
    if decay is None:
        return

    st.markdown("**How does the engine bug look on one mana cake lot?**")

    rows = []
    for r in decay["corrected"]:
        rows.append({"date": r["date"], "quality": r["quality"], "engine": "corrected"})
    for r in decay["legacy"]:
        rows.append({"date": r["date"], "quality": r["quality"], "engine": "old engine"})

    if not rows:
        return

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])

    chart = alt.Chart(df).mark_line(strokeWidth=2).encode(
        x=alt.X("date:T", title="Day"),
        y=alt.Y("quality:Q", title="Quality"),
        color=alt.Color("engine:N",
                        scale=alt.Scale(domain=["corrected", "old engine"],
                                        range=[_GOLD, _RED]),
                        legend=alt.Legend(title="Engine")),
        strokeDash=alt.StrokeDash("engine:N",
                                   scale=alt.Scale(domain=["corrected", "old engine"],
                                                   range=[[1, 0], [6, 4]]),
                                   legend=None),
        tooltip=[
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("engine:N"),
            alt.Tooltip("quality:Q"),
        ],
    )
    st.altair_chart(chart, use_container_width=True)
    st.caption(
        f"Item {decay['item_id']}: Conjured items degrade at 2x the normal rate. "
        f"The old engine applied 1x, so quality stayed higher and prices were wrong."
    )


def _render_profile(violations):
    """Table of data quality issues found in the raw feed, in plain English."""
    if not violations:
        return

    st.markdown("**What was wrong with the raw feed?**")

    failed = []
    for rule, count, _example in violations:
        if count == 0:
            continue
        desc, fix = _ISSUE_MAP.get(rule, (rule, "Reviewed"))
        failed.append({"Issue": desc, "Rows": count, "Fix": fix})

    if not failed:
        st.success("All checks passed.")
        return

    df = pd.DataFrame(failed)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render(data):
    violations = data.get("profile_violations", [])
    comp = data.get("comparison")
    decay = data.get("decay_chart")

    if not violations and comp is None and decay is None:
        st.info("No data quality information available. "
                "Run `gmake dashboard` to build the data folders.")
        return

    st.caption(
        "Data quality checks on the raw feed, and the effect of "
        "fixing the Conjured engine bug."
    )

    _render_comparison_a(comp)

    _hr()
    _render_decay(decay)

    _hr()
    _render_comparison_b(comp)

    _hr()
    _render_profile(violations)
