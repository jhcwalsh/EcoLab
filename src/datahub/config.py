from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class DatabaseConfig:
    path: Path


@dataclass(frozen=True)
class WorldBankSeriesConfig:
    series_id: str
    title: str
    category: str
    units: str
    country: str = "all"


@dataclass(frozen=True)
class TreasurySeriesConfig:
    series_id: str
    title: str
    category: str
    units: str
    endpoint: str
    date_field: str
    value_field: str
    filters: str | None = None


@dataclass(frozen=True)
class FredSeriesConfig:
    series_id: str
    title: str
    category: str
    units: str


@dataclass(frozen=True)
class OecdSeriesConfig:
    series_id: str
    title: str
    category: str
    units: str
    dataset: str
    key: str
    frequency_hint: str | None = None


@dataclass(frozen=True)
class EcbSeriesConfig:
    series_id: str
    title: str
    category: str
    units: str
    flow_ref: str
    key: str
    frequency_hint: str | None = None


@dataclass(frozen=True)
class MarketSeriesConfig:
    ticker: str
    title: str
    category: str
    units: str


@dataclass(frozen=True)
class Catalog:
    database: DatabaseConfig
    world_bank: list[WorldBankSeriesConfig]
    treasury: list[TreasurySeriesConfig]
    fred: list[FredSeriesConfig]
    oecd: list[OecdSeriesConfig]
    ecb: list[EcbSeriesConfig]
    market: list[MarketSeriesConfig]


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_catalog(path: str | Path | None = None) -> Catalog:
    catalog_path = Path(path) if path else project_root() / "config" / "catalog.toml"
    raw = tomllib.loads(catalog_path.read_text(encoding="utf-8"))

    database = DatabaseConfig(path=project_root() / raw["database"]["path"])
    world_bank = [WorldBankSeriesConfig(**item) for item in raw.get("world_bank", [])]
    treasury = [TreasurySeriesConfig(**item) for item in raw.get("treasury", [])]
    fred = [FredSeriesConfig(**item) for item in raw.get("fred", [])]
    oecd = [OecdSeriesConfig(**item) for item in raw.get("oecd", [])]
    ecb = [EcbSeriesConfig(**item) for item in raw.get("ecb", [])]
    market = [MarketSeriesConfig(**item) for item in raw.get("market", [])]
    return Catalog(
        database=database,
        world_bank=world_bank,
        treasury=treasury,
        fred=fred,
        oecd=oecd,
        ecb=ecb,
        market=market,
    )
