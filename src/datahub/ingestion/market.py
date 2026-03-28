from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
import yfinance as yf

from datahub.config import MarketSeriesConfig


def fetch_series(config: MarketSeriesConfig, start_date: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    effective_start = None
    if start_date:
        effective_start = (pd.Timestamp(start_date) - pd.Timedelta(days=7)).strftime("%Y-%m-%d")

    frame = yf.download(
        tickers=config.ticker,
        start=effective_start,
        period=None if effective_start else "max",
        interval="1d",
        auto_adjust=True,
        actions=False,
        progress=False,
        timeout=30,
    )
    if frame is None or frame.empty:
        return [], {"title": config.title, "frequency": "daily", "metadata": {"source": "Yahoo Finance"}}

    if isinstance(frame.columns, pd.MultiIndex):
        close_series = frame["Close"].iloc[:, 0]
        volume_series = frame["Volume"].iloc[:, 0] if "Volume" in frame else None
    else:
        close_series = frame["Close"]
        volume_series = frame["Volume"] if "Volume" in frame else None

    rows: list[dict[str, Any]] = []
    for index, value in close_series.items():
        metadata: dict[str, Any] = {}
        if volume_series is not None:
            raw_volume = volume_series.loc[index]
            metadata["volume"] = None if pd.isna(raw_volume) else float(raw_volume)
        rows.append(
            {
                "observation_date": pd.Timestamp(index).strftime("%Y-%m-%d"),
                "value": None if pd.isna(value) else float(value),
                "metadata": metadata,
            }
        )

    rows.sort(key=lambda row: row["observation_date"])
    return rows, {
        "title": config.title,
        "frequency": "daily",
        "metadata": {
            "source": "Yahoo Finance via yfinance",
            "ticker": config.ticker,
            "retrieved_at": datetime.utcnow().isoformat(timespec="seconds"),
        },
    }
