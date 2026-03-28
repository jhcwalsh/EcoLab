from __future__ import annotations

from datetime import datetime
from io import StringIO
from typing import Any

import pandas as pd
import requests

from datahub.config import EcbSeriesConfig
from datahub.ingestion.common import normalize_time_period


BASE_URL = "https://data-api.ecb.europa.eu/service/data"


def fetch_series(config: EcbSeriesConfig, start_date: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = f"{BASE_URL}/{config.flow_ref}/{config.key}"
    params = {
        "format": "csvdata",
    }
    if start_date:
        params["startPeriod"] = start_date

    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    frame = pd.read_csv(StringIO(response.text))
    if frame.empty:
        return [], {"title": config.title, "frequency": config.frequency_hint or "varies", "metadata": {"source": "ECB Data API"}}

    rows: list[dict[str, Any]] = []
    for _, row in frame.iterrows():
        value = row.get("OBS_VALUE")
        rows.append(
            {
                "observation_date": normalize_time_period(str(row["TIME_PERIOD"])),
                "value": None if pd.isna(value) else float(value),
                "metadata": {
                    "obs_status": row.get("OBS_STATUS"),
                    "series_key": row.get("KEY"),
                },
            }
        )

    rows.sort(key=lambda row: row["observation_date"])
    return rows, {
        "title": str(frame["TITLE"].iloc[0]) if "TITLE" in frame.columns and not frame.empty else config.title,
        "frequency": config.frequency_hint or str(frame["FREQ"].iloc[0]).lower(),
        "metadata": {
            "source": "ECB Data API",
            "flow_ref": config.flow_ref,
            "key": config.key,
            "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
        },
    }
