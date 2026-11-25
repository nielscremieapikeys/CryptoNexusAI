"""Data Gateway & Store — typedefinities voor CryptoNexusAI fase 1.

Alle tijdstempels zijn UTC. Geen verzonnen marktgegevens: elke rij
verwijst naar een geverifieerde bron.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator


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
    """Eén OHLCV-candle met bronvermelding en UTC-tijdstempels.

    volume mag None zijn wanneer de bron geen volume levert (bijv. CoinGecko OHLC).
    quote_currency is de prijsvaluta (USDT voor Binance-paren, USD voor CoinGecko).
    is_complete=False voor de nog lopende candle die later geüpdatet moet worden.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    symbol: str = Field(..., description="Handelspaar of asset-label, bijv. BTCUSDT of BTC-USD")
    interval: Interval
    open_time: datetime = Field(..., description="Candle openingstijd (UTC)")
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = Field(
        default=None,
        description="Basisvolume; None als de bron geen volume levert",
    )
    close_time: datetime = Field(..., description="Candle sluitingstijd (UTC)")
    source: DataSource
    quote_currency: str = Field(
        default="USDT",
        description="Prijsvaluta: USDT (Binance) of USD (CoinGecko), nooit verwisselen",
    )
    is_complete: bool = Field(
        default=True,
        description="False voor de nog open candle die later moet worden bijgewerkt",
    )
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def asset(self) -> str:
        """Base-asset uit het symbool."""
        if self.symbol.endswith("USDT"):
            return self.symbol[:-4]
        if self.symbol.endswith("-USD"):
            return self.symbol[:-4]
        if "-" in self.symbol:
            return self.symbol.split("-")[0]
        return self.symbol

    @model_validator(mode="after")
    def _basic_ohlc_sanity(self) -> "OHLCV":
        if self.high < self.low:
            raise ValueError(f"high < low: {self.high} < {self.low}")
        if self.open <= 0 or self.high <= 0 or self.low <= 0 or self.close <= 0:
            raise ValueError("OHLC-prijzen moeten positief zijn")
        if self.volume is not None and self.volume < 0:
            raise ValueError("volume mag niet negatief zijn")
        # high >= max(open, close); low <= min(open, close)
        if self.high < self.open:
            raise ValueError("high moet >= open zijn")
        if self.high < self.close:
            raise ValueError("high moet >= close zijn")
        if self.low > self.open:
            raise ValueError("low moet <= open zijn")
        if self.low > self.close:
            raise ValueError("low moet <= close zijn")
        return self


class FreshnessCheck(BaseModel):
    """Resultaat van een dataversheidscontrole.

    Onderscheidt:
    - age_seconds: leeftijd van de laatste candle open_time t.o.v. nu
    - is_fresh: of die leeftijd binnen max_age_seconds valt
    - incomplete_open: of de nieuwste candle nog niet gesloten is
    """

    symbol: str
    interval: Interval
    source: DataSource
    last_open_time: datetime | None
    age_seconds: float | None
    is_fresh: bool
    max_age_seconds: int
    incomplete_open: bool = False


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
    invalid_ohlc: int = 0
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