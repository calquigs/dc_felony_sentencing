"""
DC Sentencing Disparity Explorer — Streamlit app.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.load_data import get_sentencing_df, CACHE_PATH

CATEGORY_ORDERS = {
    "OFFENSE_TYPE": ["Homicide", "Violent", "Sex", "Weapon", "Drug", "Property", "Other"],
    "OFFENSE_SEVERITY_GROUP": ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "D1", "D2", "D3", "D4", "Other"],
    "RACE": [
        "Black", "White", "Hispanic", "Asian",
        "Native American", "Pacific Islander", "Other or Unknown",
    ],
}

st.set_page_config(page_title="DC Sentencing Disparity", layout="wide")

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Data & filters")
    refresh = st.button("Refresh data from Open Data DC")
    st.caption("Use Refresh to re-download the latest CSV and overwrite the local cache.")

    st.divider()
    metric = st.radio(
        "Metric",
        options=["Imposed Sentence Length", "Incarceration Rate"],
        index=0,
    )


# ── Load data ────────────────────────────────────────────────────────────────
@st.cache_data
def load_data(refresh: bool = False):
    return get_sentencing_df(refresh=refresh)

df = load_data(refresh=refresh)
if refresh:
    st.cache_data.clear()

# ── Sidebar filters ──────────────────────────────────────────────────────────
years = sorted(df["SENTENCE_YEAR"].dropna().unique().astype(int).tolist())
offense_types = sorted(df["OFFENSE_TYPE"].dropna().unique().tolist())

with st.sidebar:
    st.divider()
    st.subheader("Filters")
    year_range = st.select_slider(
        "Sentence year",
        options=years,
        value=(min(years), max(years)) if years else (2010, 2024),
    )
    if isinstance(year_range, (list, tuple)):
        year_min, year_max = year_range[0], year_range[1]
    else:
        year_min = year_max = year_range

    selected_offense_types = st.multiselect(
        "Offense type",
        options=offense_types,
        default=offense_types,
        key="offense_type",
    )
    min_n = st.slider(
        "Minimum group size (n)",
        min_value=1,
        max_value=50,
        value=5,
        help="Hide groups with fewer than this many observations to avoid misleading charts.",
    )

    # if metric == "Imposed Sentence Length":
    #     max_months = st.slider(
    #         "Cap sentence (months) for chart",
    #         min_value=12,
    #         max_value=int(df['SENTENCE_IMPOSED_MONTHS'].max()),
    #         value=600,
    #         step=12,
    #         help="Sentences above this are excluded from the chart for readability.",
    #     )

# ── Apply base filters ───────────────────────────────────────────────────────
mask = (
    (df["SENTENCE_YEAR"] >= year_min)
    & (df["SENTENCE_YEAR"] <= year_max)
    & (df["OFFENSE_TYPE"].isin(selected_offense_types))
)
if metric == "Imposed Sentence Length":
    mask &= df["SENTENCE_IMPOSED_MONTHS"].notna()
    # mask &= df["SENTENCE_IMPOSED_MONTHS"] <= max_months

df_filtered = df.loc[mask].copy()

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("DC Sentencing Disparity Explorer")
st.caption(
    "Exploratory view of felony sentencing in the District of Columbia. "
    "Visualizations are descriptive and not causal. See the "
    "[SCDC Data Dictionary](https://scdc.dc.gov/node/1207057) for definitions."
)
st.write(f"**{len(df_filtered):,}** sentencing records (filtered from {len(df):,} total).")

# ── Chart controls ────────────────────────────────────────────────────────────
col_a, col_b = st.columns(2)
with col_a:
    x_axis = st.radio(
        "X-axis",
        options=["Offense type", "Offense severity group"],
        horizontal=True,
        key="x_axis",
    )
with col_b:
    color_by = st.radio(
        "Color by",
        options=["Race", "Gender", "Age group"],
        horizontal=True,
        key="color_by",
    )

x_col = "OFFENSE_TYPE" if x_axis == "Offense type" else "OFFENSE_SEVERITY_GROUP"
color_col = {"Race": "RACE", "Gender": "GENDER", "Age group": "AGE_GROUP"}[color_by]

cat_orders = {col: CATEGORY_ORDERS[col] for col in [x_col, color_col] if col in CATEGORY_ORDERS}

# ── Build chart ───────────────────────────────────────────────────────────────
if metric == "Imposed Sentence Length":
    chart_df = df_filtered.dropna(subset=[x_col, color_col, "SENTENCE_IMPOSED_MONTHS"])

    group_sizes = chart_df.groupby([x_col, color_col]).size().reset_index(name="n")
    hidden = int((group_sizes["n"] < min_n).sum())
    keep = group_sizes.loc[group_sizes["n"] >= min_n, [x_col, color_col]]
    chart_df = chart_df.merge(keep, on=[x_col, color_col], how="inner")
    group_sizes = group_sizes[group_sizes["n"] >= min_n].reset_index(drop=True)

    if chart_df.empty:
        st.info("No data after filters. Widen year range, offense types, or lower minimum group size.")
    else:
        fig = px.box(
            chart_df,
            x=x_col,
            y="SENTENCE_IMPOSED_MONTHS",
            color=color_col,
            category_orders=cat_orders,
            title=f"Imposed sentence length by {x_axis} and {color_by}",
        )

        trace_names = [t.name for t in fig.data]
        data_cats = set()
        for t in fig.data:
            data_cats.update(t.x)
        if x_col in cat_orders:
            x_cats = [c for c in cat_orders[x_col] if c in data_cats]
        else:
            x_cats = list(dict.fromkeys(cat for t in fig.data for cat in t.x))
        n_traces = len(trace_names)
        step = (1 - 0.3) / max(n_traces, 1)  # 0.3 = default boxgroupgap

        for _, row in group_sizes.iterrows():
            cat = row[x_col]
            color_name = str(row[color_col])
            if cat not in x_cats or color_name not in trace_names:
                continue
            cat_idx = x_cats.index(cat)
            trace_idx = trace_names.index(color_name)
            x_pos = cat_idx + (trace_idx - (n_traces - 1) / 2) * step
            fig.add_annotation(
                x=x_pos, y=-0.03, yref="paper", yanchor="bottom",
                text=f"n={row['n']}", showarrow=False,
                font=dict(size=12), textangle=-45,
            )

        fig.update_layout(
            xaxis_title=x_axis,
            yaxis_title="Sentence imposed (months)",
            legend_title=color_by,
            yaxis_range=[0, None],
            boxmode="group",
            height=550,
            margin=dict(t=80),
        )
        st.plotly_chart(fig, use_container_width=True)
        if hidden:
            st.caption(f"{hidden} group(s) with fewer than {min_n} observations hidden.")

else:
    chart_df = df_filtered.dropna(subset=[x_col, color_col, "SENTENCE_TYPE"])
    chart_df["IS_INCARCERATION"] = (chart_df["SENTENCE_TYPE"] == "Incarceration").astype(int)

    if chart_df.empty:
        st.info("No data after filters. Widen year range or offense types.")
    else:
        rate_df = (
            chart_df
            .groupby([x_col, color_col], as_index=False)
            .agg(
                total=("IS_INCARCERATION", "count"),
                incarcerated=("IS_INCARCERATION", "sum"),
            )
        )
        rate_df["incarceration_rate"] = rate_df["incarcerated"] / rate_df["total"]

        hidden = int((rate_df["total"] < min_n).sum())
        rate_df = rate_df[rate_df["total"] >= min_n].reset_index(drop=True)

        if rate_df.empty:
            st.info("No groups meet the minimum size. Lower the minimum group size filter.")
        else:
            fig = px.bar(
                rate_df,
                x=x_col,
                y="incarceration_rate",
                color=color_col,
                barmode="group",
                category_orders=cat_orders,
                title=f"Incarceration rate by {x_axis} and {color_by}",
                text=rate_df["total"].apply(lambda t: f"n={t}"),
                hover_data={"total": True, "incarcerated": True},
            )
            fig.update_traces(textposition="outside", textfont_size=9)
            fig.update_layout(
                xaxis_title=x_axis,
                yaxis_title="Incarceration rate",
                yaxis_tickformat=".0%",
                legend_title=color_by,
                yaxis_range=[0, 1.12],
                height=550,
            )
            st.plotly_chart(fig, use_container_width=True)
            if hidden:
                st.caption(f"{hidden} group(s) with fewer than {min_n} observations hidden.")

# ── Data source ───────────────────────────────────────────────────────────────
with st.expander("Data source"):
    st.markdown(
        "Data: [Open Data DC — Felony Sentences](https://opendata.dc.gov/datasets/DCGIS::felony-sentences) "
        "(Guidelines Reporting Information Data / GRID). One row per felony count sentenced. "
        "Cache file: `data/felony_sentences.csv`. Use **Refresh data** in the sidebar to re-download."
    )
    if CACHE_PATH.exists():
        st.caption(f"Cached file: `{CACHE_PATH}`")
