from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from datahub.db import connect, initialize_database, latest_sync_run, observations_for_series, series_overview


def load_overview_frame(db_path: str) -> tuple[pd.DataFrame, dict | None]:
    initialize_database(db_path)
    with connect(db_path) as conn:
        rows = series_overview(conn)
        run = latest_sync_run(conn)
    frame = pd.DataFrame([dict(row) for row in rows])
    return frame, dict(run) if run else None


def load_series_frame(db_path: str, series_id: int) -> pd.DataFrame:
    with connect(db_path) as conn:
        rows = observations_for_series(conn, series_id=series_id)
    frame = pd.DataFrame([dict(row) for row in rows])
    if frame.empty:
        return frame
    frame["observation_date"] = pd.to_datetime(frame["observation_date"])
    return frame


def format_sync_details(run: dict | None) -> str:
    if not run:
        return "No sync has been run yet."
    details = json.loads(run["details_json"]) if run.get("details_json") else {}
    return (
        f"Status: {run['status']}  \n"
        f"Started: {run['started_at']}  \n"
        f"Finished: {run['finished_at']}  \n"
        f"Details: `{json.dumps(details, sort_keys=True)}`"
    )


def get_sync_status(db_path: str, *, cadence_hours: int = 24) -> dict:
    initialize_database(db_path)
    with connect(db_path) as conn:
        run = latest_sync_run(conn)
    latest = dict(run) if run else None
    if not latest or not latest.get("finished_at"):
        return {
            "latest_run": latest,
            "status": "never run",
            "hours_since_success": "n/a",
            "is_due": True,
        }

    finished_at = datetime.fromisoformat(latest["finished_at"])
    hours_since = (datetime.now(timezone.utc) - finished_at).total_seconds() / 3600
    return {
        "latest_run": latest,
        "status": latest["status"],
        "hours_since_success": f"{hours_since:.1f}",
        "is_due": hours_since >= cadence_hours,
    }
