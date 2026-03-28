from __future__ import annotations

from datetime import datetime
from typing import Any

import requests

from datahub.config import WorldBankSeriesConfig


BASE_URL = "https://api.worldbank.org/v2"


def _parse_year_date(value: str) -> str:
    return f"{int(value):04d}-12-31"


def fetch_series(config: WorldBankSeriesConfig) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = f"{BASE_URL}/country/{config.country}/indicator/{config.series_id}"
    params = {
        "format": "json",
        "per_page": 20000,
    }
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2:
        raise ValueError(f"Unexpected World Bank payload for {config.series_id}")

    meta = payload[0]
    data = payload[1]
    rows: list[dict[str, Any]] = []
    title = config.title
    frequency = "annual"

    for item in data:
        value = item.get("value")
        year = item.get("date")
        country = item.get("country", {}).get("value")
        if year is None:
            continue
        rows.append(
            {
                "observation_date": _parse_year_date(year),
                "value": float(value) if value is not None else None,
                "metadata": {"country": country},
            }
        )
        indicator = item.get("indicator", {})
        if indicator.get("value"):
            title = indicator["value"]

    rows.sort(key=lambda row: row["observation_date"])
    source_meta = {
        "pages": meta.get("pages"),
        "total": meta.get("total"),
        "source": "World Bank Indicators API",
        "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
    }
    return rows, {"title": title, "frequency": frequency, "metadata": source_meta}
