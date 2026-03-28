from __future__ import annotations

from datetime import datetime
from typing import Any

import requests

from datahub.config import TreasurySeriesConfig


BASE_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"


def _build_filter(config: TreasurySeriesConfig, start_date: str | None) -> str | None:
    filters: list[str] = []
    if config.filters:
        filters.append(config.filters)
    if start_date:
        filters.append(f"{config.date_field}:gte:{start_date}")
    return ",".join(filters) if filters else None


def fetch_series(config: TreasurySeriesConfig, start_date: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    page_number = 1
    page_size = 10000

    while True:
        params = {
            "format": "json",
            "fields": f"{config.date_field},{config.value_field}",
            "sort": config.date_field,
            "page[number]": page_number,
            "page[size]": page_size,
        }
        filter_value = _build_filter(config, start_date)
        if filter_value:
            params["filter"] = filter_value

        response = requests.get(f"{BASE_URL}/{config.endpoint}", params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()

        for item in payload.get("data", []):
            raw_value = item.get(config.value_field)
            rows.append(
                {
                    "observation_date": item[config.date_field],
                    "value": float(raw_value) if raw_value not in (None, "", "null") else None,
                    "metadata": {},
                }
            )

        meta = payload.get("meta", {})
        total_pages = int(meta.get("total-pages", page_number))
        if page_number >= total_pages:
            break
        page_number += 1

    rows.sort(key=lambda row: row["observation_date"])
    return rows, {
        "title": config.title,
        "frequency": "varies",
        "metadata": {
            "source": "U.S. Treasury Fiscal Data API",
            "endpoint": config.endpoint,
            "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
        },
    }
