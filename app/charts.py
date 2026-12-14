import altair as alt
import pandas as pd
import streamlit as st

from theme import COLORS

CHART_HEIGHT = 280
BAR_SIZE = 26
X_DOMAIN = [0, 200]


def bar_chart(df, y_field, x_field, title, color_field, label_col=None,
              height=None, y_tooltip_title="Category"):
    """Horizontal bar chart with break-even line at 100 and value labels."""
    st.markdown(f"**{title}**")

    bars = alt.Chart(df).mark_bar(size=BAR_SIZE).encode(
        y=alt.Y(f"{y_field}:N", sort=None, title=None),
        x=alt.X(f"{x_field}:Q", title="Gold back per 100 spent",
                scale=alt.Scale(domain=X_DOMAIN, nice=False)),
        color=alt.Color(
            f"{color_field}:N", legend=None,
            scale=alt.Scale(
                domain=list(df[color_field].unique()),
                range=[COLORS.get(v, COLORS["old_engine"])
                       for v in df[color_field].unique()],
            ),
        ),
        tooltip=[
            alt.Tooltip(f"{y_field}:N", title=y_tooltip_title),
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

    ref_line, ref_label = breakeven_rule()

    st.altair_chart(
        (bars + value_labels + ref_line + ref_label).properties(
            height=height or CHART_HEIGHT,
        ),
        width="stretch",
    )


def breakeven_rule():
    """Dashed vertical line at 100 with 'break-even' label."""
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
    return ref_line, ref_label


def breakeven_hrule():
    """Dashed horizontal line at 100 with 'break-even' label."""
    ref_df = pd.DataFrame({"y": [100], "label": ["break-even"]})
    ref_line = alt.Chart(ref_df).mark_rule(
        strokeWidth=1.5, strokeDash=[6, 3],
    ).encode(y="y:Q", color=alt.value("currentColor"), opacity=alt.value(0.4))
    ref_label = alt.Chart(ref_df).mark_text(
        align="left", dx=3, fontSize=10,
        baseline="bottom",
    ).encode(
        y="y:Q", x=alt.value(5), text="label:N",
        color=alt.value("currentColor"), opacity=alt.value(0.5),
    )
    return ref_line, ref_label
