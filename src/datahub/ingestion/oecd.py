from __future__ import annotations

from datetime import datetime
from io import StringIO
from typing import Any

import pandas as pd
import requests

from datahub.config import OecdSeriesConfig
from datahub.ingestion.common import normalize_time_period


BASE_URL = "https://sdmx.oecd.org/public/rest/data"


def fetch_series(config: OecdSeriesConfig, start_date: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = f"{BASE_URL}/{config.dataset}/{config.key}"
    params = {
        "format": "csvfilewithlabels",
    }
    if start_date:
        params["startPeriod"] = start_date[:7]

    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    frame = pd.read_csv(StringIO(response.text))
    if frame.empty:
        return [], {"title": config.title, "frequency": config.frequency_hint or "varies", "metadata": {"source": "OECD SDMX API"}}

    rows: list[dict[str, Any]] = []
    for _, row in frame.iterrows():
        value = row.get("OBS_VALUE")
        rows.append(
            {
                "observation_date": normalize_time_period(str(row["TIME_PERIOD"])),
                "value": None if pd.isna(value) else float(value),
                "metadata": {
                    "ref_area": row.get("REF_AREA"),
                    "measure": row.get("MEASURE"),
                    "unit_measure": row.get("UNIT_MEASURE"),
                    "obs_status": row.get("OBS_STATUS"),
                },
            }
        )

    rows.sort(key=lambda row: row["observation_date"])
    return rows, {
        "title": config.title,
        "frequency": config.frequency_hint or str(frame["FREQ"].iloc[0]).lower(),
        "metadata": {
            "source": "OECD SDMX API",
            "dataset": config.dataset,
            "key": config.key,
            "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
        },
    }
