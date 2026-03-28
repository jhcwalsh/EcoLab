from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Iterable


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS series (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    series_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    category TEXT,
    units TEXT,
    frequency TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    first_observation TEXT,
    last_observation TEXT,
    observation_count INTEGER NOT NULL DEFAULT 0,
    last_synced_at TEXT
);

CREATE TABLE IF NOT EXISTS observations (
    series_id INTEGER NOT NULL,
    observation_date TEXT NOT NULL,
    value REAL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (series_id, observation_date),
    FOREIGN KEY (series_id) REFERENCES series(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sync_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_observations_series_date
ON observations(series_id, observation_date DESC);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def connect(db_path: str | Path):
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def initialize_database(db_path: str | Path) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def create_sync_run(conn: sqlite3.Connection) -> int:
    cursor = conn.execute(
        "INSERT INTO sync_runs(started_at, status) VALUES (?, ?)",
        (utc_now_iso(), "running"),
    )
    return int(cursor.lastrowid)


def finish_sync_run(conn: sqlite3.Connection, sync_run_id: int, status: str, details: dict) -> None:
    conn.execute(
        """
        UPDATE sync_runs
        SET finished_at = ?, status = ?, details_json = ?
        WHERE id = ?
        """,
        (utc_now_iso(), status, json.dumps(details, sort_keys=True), sync_run_id),
    )


def upsert_series(
    conn: sqlite3.Connection,
    *,
    source: str,
    series_key: str,
    title: str,
    category: str,
    units: str,
    frequency: str,
    metadata: dict,
) -> int:
    conn.execute(
        """
        INSERT INTO series(source, series_key, title, category, units, frequency, metadata_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(series_key) DO UPDATE SET
            source = excluded.source,
            title = excluded.title,
            category = excluded.category,
            units = excluded.units,
            frequency = excluded.frequency,
            metadata_json = excluded.metadata_json
        """,
        (source, series_key, title, category, units, frequency, json.dumps(metadata, sort_keys=True)),
    )
    row = conn.execute("SELECT id FROM series WHERE series_key = ?", (series_key,)).fetchone()
    return int(row["id"])


def upsert_observations(
    conn: sqlite3.Connection,
    *,
    series_id: int,
    rows: Iterable[dict],
) -> int:
    prepared_rows = [
        (
            series_id,
            row["observation_date"],
            row.get("value"),
            json.dumps(row.get("metadata", {}), sort_keys=True),
            utc_now_iso(),
        )
        for row in rows
    ]
    if not prepared_rows:
        return 0
    conn.executemany(
        """
        INSERT INTO observations(series_id, observation_date, value, metadata_json, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(series_id, observation_date) DO UPDATE SET
            value = excluded.value,
            metadata_json = excluded.metadata_json,
            updated_at = excluded.updated_at
        """,
        prepared_rows,
    )
    return len(prepared_rows)


def refresh_series_stats(conn: sqlite3.Connection, series_id: int) -> None:
    conn.execute(
        """
        UPDATE series
        SET
            first_observation = (
                SELECT MIN(observation_date) FROM observations WHERE series_id = ?
            ),
            last_observation = (
                SELECT MAX(observation_date) FROM observations WHERE series_id = ?
            ),
            observation_count = (
                SELECT COUNT(*) FROM observations WHERE series_id = ?
            ),
            last_synced_at = ?
        WHERE id = ?
        """,
        (series_id, series_id, series_id, utc_now_iso(), series_id),
    )


def latest_observation_date(conn: sqlite3.Connection, series_id: int) -> str | None:
    row = conn.execute(
        "SELECT MAX(observation_date) AS last_date FROM observations WHERE series_id = ?",
        (series_id,),
    ).fetchone()
    return row["last_date"] if row and row["last_date"] else None


def series_overview(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT
            id,
            source,
            series_key,
            title,
            category,
            units,
            frequency,
            first_observation,
            last_observation,
            observation_count,
            last_synced_at
        FROM series
        ORDER BY source, category, title
        """
    ).fetchall()


def observations_for_series(
    conn: sqlite3.Connection,
    *,
    series_id: int,
    limit: int | None = None,
) -> list[sqlite3.Row]:
    sql = """
        SELECT observation_date, value, metadata_json, updated_at
        FROM observations
        WHERE series_id = ?
        ORDER BY observation_date
    """
    params: tuple[object, ...] = (series_id,)
    if limit:
        sql += " LIMIT ?"
        params = (series_id, limit)
    return conn.execute(sql, params).fetchall()


def latest_sync_run(conn: sqlite3.Connection) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT id, started_at, finished_at, status, details_json
        FROM sync_runs
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()
