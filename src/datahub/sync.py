from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from datahub.config import Catalog
from datahub.db import (
    connect,
    create_sync_run,
    finish_sync_run,
    initialize_database,
    latest_observation_date,
    latest_sync_run,
    refresh_series_stats,
    upsert_observations,
    upsert_series,
)
from datahub.ingestion.ecb import fetch_series as fetch_ecb_series
from datahub.ingestion.fred import fetch_series as fetch_fred_series
from datahub.ingestion.market import fetch_series as fetch_market_series
from datahub.ingestion.oecd import fetch_series as fetch_oecd_series
from datahub.ingestion.treasury import fetch_series as fetch_treasury_series
from datahub.ingestion.world_bank import fetch_series as fetch_world_bank_series


def sync_all(catalog: Catalog) -> dict[str, Any]:
    initialize_database(catalog.database.path)
    summary: dict[str, Any] = {
        "series_processed": 0,
        "observations_written": 0,
        "errors": [],
        "source_counts": Counter(),
    }

    with connect(catalog.database.path) as conn:
        sync_run_id = create_sync_run(conn)
        for config in catalog.world_bank:
            try:
                series_key = f"world_bank:{config.country}:{config.series_id}"
                series_id = upsert_series(
                    conn,
                    source="world_bank",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency="annual",
                    metadata={"country": config.country, "series_id": config.series_id},
                )
                rows, meta = fetch_world_bank_series(config)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["world_bank"] += 1
                upsert_series(
                    conn,
                    source="world_bank",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"country": config.country, "series_id": config.series_id},
                )
            except Exception as exc:
                summary["errors"].append(f"world_bank:{config.series_id}: {exc}")

        for config in catalog.treasury:
            try:
                series_key = f"treasury:{config.series_id}"
                series_id = upsert_series(
                    conn,
                    source="treasury",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency="varies",
                    metadata={"endpoint": config.endpoint, "series_id": config.series_id},
                )
                start_date = latest_observation_date(conn, series_id)
                rows, meta = fetch_treasury_series(config, start_date=start_date)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["treasury"] += 1
                upsert_series(
                    conn,
                    source="treasury",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"series_id": config.series_id},
                )
            except Exception as exc:
                summary["errors"].append(f"treasury:{config.series_id}: {exc}")

        for config in catalog.fred:
            try:
                series_key = f"fred:{config.series_id}"
                series_id = upsert_series(
                    conn,
                    source="fred",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency="varies",
                    metadata={"series_id": config.series_id},
                )
                start_date = latest_observation_date(conn, series_id)
                rows, meta = fetch_fred_series(config, start_date=start_date)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["fred"] += 1
                upsert_series(
                    conn,
                    source="fred",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"series_id": config.series_id},
                )
            except Exception as exc:
                summary["errors"].append(f"fred:{config.series_id}: {exc}")

        for config in catalog.oecd:
            try:
                series_key = f"oecd:{config.series_id}"
                series_id = upsert_series(
                    conn,
                    source="oecd",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency=config.frequency_hint or "varies",
                    metadata={"dataset": config.dataset, "key": config.key, "series_id": config.series_id},
                )
                start_date = latest_observation_date(conn, series_id)
                rows, meta = fetch_oecd_series(config, start_date=start_date)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["oecd"] += 1
                upsert_series(
                    conn,
                    source="oecd",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"series_id": config.series_id},
                )
            except Exception as exc:
                summary["errors"].append(f"oecd:{config.series_id}: {exc}")

        for config in catalog.ecb:
            try:
                series_key = f"ecb:{config.series_id}"
                series_id = upsert_series(
                    conn,
                    source="ecb",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency=config.frequency_hint or "varies",
                    metadata={"flow_ref": config.flow_ref, "key": config.key, "series_id": config.series_id},
                )
                start_date = latest_observation_date(conn, series_id)
                rows, meta = fetch_ecb_series(config, start_date=start_date)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["ecb"] += 1
                upsert_series(
                    conn,
                    source="ecb",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"series_id": config.series_id},
                )
            except Exception as exc:
                summary["errors"].append(f"ecb:{config.series_id}: {exc}")

        for config in catalog.market:
            try:
                series_key = f"market:{config.ticker}"
                series_id = upsert_series(
                    conn,
                    source="market",
                    series_key=series_key,
                    title=config.title,
                    category=config.category,
                    units=config.units,
                    frequency="daily",
                    metadata={"ticker": config.ticker},
                )
                start_date = latest_observation_date(conn, series_id)
                rows, meta = fetch_market_series(config, start_date=start_date)
                written = upsert_observations(conn, series_id=series_id, rows=rows)
                refresh_series_stats(conn, series_id)
                summary["series_processed"] += 1
                summary["observations_written"] += written
                summary["source_counts"]["market"] += 1
                upsert_series(
                    conn,
                    source="market",
                    series_key=series_key,
                    title=meta["title"],
                    category=config.category,
                    units=config.units,
                    frequency=meta["frequency"],
                    metadata=meta["metadata"] | {"ticker": config.ticker},
                )
            except Exception as exc:
                summary["errors"].append(f"market:{config.ticker}: {exc}")

        summary["source_counts"] = dict(summary["source_counts"])
        status = "success" if not summary["errors"] else "partial_success"
        finish_sync_run(conn, sync_run_id, status, summary)
        return summary


def sync_if_due(catalog: Catalog, *, cadence_hours: int = 24) -> dict[str, Any]:
    initialize_database(catalog.database.path)
    with connect(catalog.database.path) as conn:
        run = latest_sync_run(conn)

    if run and run["finished_at"]:
        finished_at = datetime.fromisoformat(run["finished_at"])
        age_hours = (datetime.now(timezone.utc) - finished_at).total_seconds() / 3600
        if age_hours < cadence_hours and run["status"] in {"success", "partial_success"}:
            return {
                "action": "skipped",
                "message": f"Last sync finished {age_hours:.1f} hours ago; daily update is not due yet.",
                "summary": None,
            }

    return {
        "action": "synced",
        "message": "Sync completed.",
        "summary": sync_all(catalog),
    }
