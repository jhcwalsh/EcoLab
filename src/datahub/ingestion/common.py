from __future__ import annotations

import re

import pandas as pd


def normalize_time_period(value: str) -> str:
    raw = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw
    if re.fullmatch(r"\d{4}", raw):
        return f"{raw}-12-31"
    if re.fullmatch(r"\d{4}-\d{2}", raw):
        return str(pd.Period(raw, freq="M").end_time.date())
    if re.fullmatch(r"\d{4}-Q[1-4]", raw):
        return str(pd.Period(raw, freq="Q").end_time.date())
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*", raw):
        return pd.Timestamp(raw).strftime("%Y-%m-%d")
    return pd.Timestamp(raw).strftime("%Y-%m-%d")
