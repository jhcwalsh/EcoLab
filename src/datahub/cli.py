from __future__ import annotations

import argparse
import json

from datahub.config import load_catalog
from datahub.db import connect, initialize_database, latest_sync_run, series_overview
from datahub.sync import sync_all, sync_if_due


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Economic and financial data hub")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("sync", help="Backfill or incrementally update all configured series")
    subparsers.add_parser("sync-daily", help="Run sync only if the last successful update is older than 24 hours")
    subparsers.add_parser("status", help="Show tracked series and last sync status")
    return parser


def command_sync() -> int:
    catalog = load_catalog()
    summary = sync_all(catalog)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def command_status() -> int:
    catalog = load_catalog()
    initialize_database(catalog.database.path)
    with connect(catalog.database.path) as conn:
        run = latest_sync_run(conn)
        if run:
            print(f"Last sync: {run['status']} started {run['started_at']} finished {run['finished_at']}")
        else:
            print("Last sync: none")

        print("")
        for row in series_overview(conn):
            print(
                " | ".join(
                    [
                        row["series_key"],
                        row["title"],
                        row["frequency"] or "",
                        str(row["observation_count"]),
                        row["last_observation"] or "",
                    ]
                )
            )
    return 0


def command_sync_daily() -> int:
    catalog = load_catalog()
    result = sync_if_due(catalog)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "sync":
        return command_sync()
    if args.command == "sync-daily":
        return command_sync_daily()
    if args.command == "status":
        return command_status()
    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
