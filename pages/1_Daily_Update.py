from __future__ import annotations

import streamlit as st

from datahub.config import load_catalog
from datahub.sync import sync_if_due
from datahub.ui import format_sync_details, get_sync_status


st.set_page_config(page_title="Daily Update", layout="wide")

catalog = load_catalog()
status = get_sync_status(catalog.database.path)

st.title("Daily Update")
st.caption("Daily refresh route for scheduled or manual updates.")

left, right = st.columns([2, 1])
with left:
    st.markdown(
        "Use this page as the update route inside the app. The daily updater only runs when the last successful sync is older than 24 hours."
    )
with right:
    if st.button("Run Daily Update", use_container_width=True):
        with st.spinner("Checking freshness and syncing if due..."):
            result = sync_if_due(catalog)
        if result["action"] == "skipped":
            st.info(result["message"])
        else:
            st.success(f"Daily update finished. Wrote {result['summary']['observations_written']} observations.")
        st.rerun()

metric_cols = st.columns(3)
metric_cols[0].metric("Last Status", status["status"])
metric_cols[1].metric("Hours Since Success", status["hours_since_success"])
metric_cols[2].metric("Daily Update Due", "Yes" if status["is_due"] else "No")

st.markdown(format_sync_details(status["latest_run"]))

st.code(
    "$env:PYTHONPATH='src'; python -m datahub.cli sync-daily",
    language="powershell",
)

st.markdown(
    "Schedule that command once per day in Windows Task Scheduler to keep the database fresh without running unnecessary backfills."
)
