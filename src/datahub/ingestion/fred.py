from __future__ import annotations

from datetime import datetime
import os
from typing import Any

import requests

from datahub.config import FredSeriesConfig
from datahub.ingestion.common import normalize_time_period


BASE_URL = "https://api.stlouisfed.org/fred/series/observations"


def fetch_series(config: FredSeriesConfig, start_date: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("FRED_API_KEY is not set")

    params = {
        "series_id": config.series_id,
        "api_key": api_key,
        "file_type": "json",
    }
    if start_date:
        params["observation_start"] = start_date

    response = requests.get(BASE_URL, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()

    rows: list[dict[str, Any]] = []
    for item in payload.get("observations", []):
        raw_value = item.get("value")
        rows.append(
            {
                "observation_date": normalize_time_period(item["date"]),
                "value": None if raw_value in (None, ".", "") else float(raw_value),
                "metadata": {
                    "realtime_start": item.get("realtime_start"),
                    "realtime_end": item.get("realtime_end"),
                },
            }
        )

    rows.sort(key=lambda row: row["observation_date"])
    return rows, {
        "title": config.title,
        "frequency": payload.get("frequency_short") or payload.get("frequency") or "varies",
        "metadata": {
            "source": "FRED API",
            "series_id": config.series_id,
            "units": payload.get("units"),
            "notes": payload.get("notes"),
            "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
        },
    }
