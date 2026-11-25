"""Data Gateway & Store — typedefinities voor CryptoNexusAI fase 1.

Alle tijdstempels zijn UTC. Geen verzonnen marktgegevens: elke rij
verwijst naar een geverifieerde bron.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class DataSource(str, Enum):
    """Ondersteunde openbare databronnen (alleen-lezen, geen API-sleutel vereist)."""

    BINANCE_PUBLIC = "binance_public"
    COINGECKO_FREE = "coingecko_free"


class Interval(str, Enum):
    """Ondersteunde candle-intervallen."""

    ONE_MINUTE = "1m"
    FIVE_MINUTES = "5m"
    FIFTEEN_MINUTES = "15m"
    ONE_HOUR = "1h"
    FOUR_HOURS = "4h"
    ONE_DAY = "1d"


class Asset(str, Enum):
    """Ondersteunde activa (fase 1 scope)."""

    BTC = "BTC"
    ETH = "ETH"
    SOL = "SOL"
    DOGE = "DOGE"


class OHLCV(BaseModel):
    """Eén OHLCV-candle met bronvermelding en UTC-tijdstempels."""

    model_config = ConfigDict(str_strip_whitespace=True)

    symbol: str = Field(..., description="Handelspaar, bijv. BTCUSDT")
    interval: Interval
    open_time: datetime = Field(..., description="Candle openingstijd (UTC)")
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    close_time: datetime = Field(..., description="Candle sluitingstijd (UTC)")
    source: DataSource
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_closed: bool = Field(default=True, description="Of de candle afgesloten is")

    @property
    def asset(self) -> str:
        """Base-asset uit het symbool (bijv. BTC uit BTCUSDT)."""
        return self.symbol[:-4] if self.symbol.endswith("USDT") else self.symbol


class FreshnessCheck(BaseModel):
    """Resultaat van een dataversheidscontrole."""

    symbol: str
    interval: Interval
    source: DataSource
    last_open_time: datetime | None
    age_seconds: float | None
    is_fresh: bool
    max_age_seconds: int


class DataQualityReport(BaseModel):
    """Rapport over datakwaliteit na een import of update."""

    symbol: str
    interval: Interval
    source: DataSource
    total_candles: int
    duplicate_timestamps: int
    missing_intervals: list[datetime]
    out_of_order_timestamps: int
    null_values: int
    quality_score: float = Field(..., ge=0.0, le=1.0)


class StoreStats(BaseModel):
    """Opslagstatistieken voor beheer en monitoring."""

    total_rows: int
    database_size_bytes: int
    oldest_timestamp: datetime | None
    newest_timestamp: datetime | None
    symbols: list[str]
    intervals: list[str]
    sources: list[str]


class RateLimitInfo(BaseModel):
    """Rate-limit informatie per bron."""

    source: DataSource
    requests_remaining: int | None
    reset_after_seconds: int | None
    weight_used: int | None
    weight_limit: int | None


from .exceptions import (
    GatewayError,
    SourceUnavailableError,
    RateLimitExceededError,
    InvalidDataError,
    StorageError,
)


__all__ = [
    "DataSource",
    "Interval",
    "Asset",
    "OHLCV",
    "FreshnessCheck",
    "DataQualityReport",
    "StoreStats",
    "RateLimitInfo",
    "GatewayError",
    "SourceUnavailableError",
    "RateLimitExceededError",
    "InvalidDataError",
    "StorageError",
]
