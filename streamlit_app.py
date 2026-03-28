from __future__ import annotations

import streamlit as st

from datahub.config import load_catalog
from datahub.sync import sync_all
from datahub.ui import format_sync_details, load_overview_frame, load_series_frame


st.set_page_config(page_title="Economic and Financial Data Hub", layout="wide")


@st.cache_resource
def get_catalog():
    return load_catalog()

catalog = get_catalog()
db_path = str(catalog.database.path)

st.title("Economic and Financial Data Hub")
st.caption("Historical macroeconomic and market data stored locally in SQLite with repeatable syncs.")

col_a, col_b = st.columns([3, 2])
with col_a:
    st.markdown(
        "Use the catalog-backed sync pipeline to backfill data as far as each source provides, then rerun updates on a schedule."
    )
    st.page_link("pages/1_Daily_Update.py", label="Open Daily Update Route")
with col_b:
    if st.button("Run Sync Now", use_container_width=True):
        with st.spinner("Syncing data sources..."):
            summary = sync_all(catalog)
        st.success(f"Sync finished. Wrote {summary['observations_written']} observations.")
        st.rerun()

overview, latest_run = load_overview_frame(db_path)

with st.expander("Latest Sync", expanded=True):
    st.markdown(format_sync_details(latest_run))

if overview.empty:
    st.info("Database is empty. Run the initial sync to load series into SQLite.")
    st.stop()

source_values = sorted(overview["source"].dropna().unique())
category_values = sorted(overview["category"].dropna().unique())
source_filter = st.multiselect("Source", source_values, default=source_values)
category_filter = st.multiselect("Category", category_values, default=category_values)

filtered = overview[
    overview["source"].isin(source_filter)
    & overview["category"].isin(category_filter)
].copy()

if filtered.empty:
    st.warning("No series match the active filters.")
    st.stop()

metric_cols = st.columns(4)
metric_cols[0].metric("Tracked series", int(filtered.shape[0]))
metric_cols[1].metric("Observations", int(filtered["observation_count"].fillna(0).sum()))
metric_cols[2].metric("Sources", int(filtered["source"].nunique()))
metric_cols[3].metric("Categories", int(filtered["category"].nunique()))

st.subheader("Series Catalog")
st.dataframe(
    filtered[
        [
            "title",
            "source",
            "category",
            "frequency",
            "observation_count",
            "first_observation",
            "last_observation",
            "last_synced_at",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)

selected_title = st.selectbox("Select a series", filtered["title"].tolist())
selected_row = filtered.loc[filtered["title"] == selected_title].iloc[0]
series_df = load_series_frame(db_path, int(selected_row["id"]))

st.subheader(selected_row["title"])
meta_cols = st.columns(4)
meta_cols[0].metric("Source", selected_row["source"])
meta_cols[1].metric("Category", selected_row["category"])
meta_cols[2].metric("Frequency", selected_row["frequency"])
meta_cols[3].metric("Observations", int(selected_row["observation_count"]))

if series_df.empty:
    st.warning("No observations available for this series yet.")
else:
    chart_df = series_df[["observation_date", "value"]].set_index("observation_date")
    st.line_chart(chart_df)
    st.dataframe(series_df.sort_values("observation_date", ascending=False), use_container_width=True, hide_index=True)
