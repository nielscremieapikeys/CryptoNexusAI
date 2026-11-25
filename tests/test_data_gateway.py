"""Unit tests voor de Data Gateway & Store (fase 1).

Alle tests zijn offline (geen netwerk). Externe API-calls worden gesimuleerd.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from backend.data_gateway import DataGateway
from backend.data_gateway.models import (
    DataSource,
    Interval,
    Asset,
    OHLCV,
    FreshnessCheck,
    DataQualityReport,
    StoreStats,
    RateLimitInfo,
    GatewayError,
    SourceUnavailableError,
    RateLimitExceededError,
    InvalidDataError,
    StorageError,
)
from backend.data_gateway.rate_limiter import RateLimiter, RateLimitState
from backend.data_gateway.store import Store
from backend.data_gateway.validator import validate_candles, check_freshness
from backend.data_gateway.cache import Cache


# ------------------------------------------------------------------
# Model tests
# ------------------------------------------------------------------

def test_ohlcv_model_creation() -> None:
    """Een geldig OHLCV-object kan worden aangemaakt."""
    candle = OHLCV(
        symbol="BTCUSDT",
        interval=Interval.ONE_HOUR,
        open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
        open=Decimal("59421.85"),
        high=Decimal("59500.00"),
        low=Decimal("59300.00"),
        close=Decimal("59450.00"),
        volume=Decimal("10.5"),
        close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
        source=DataSource.BINANCE_PUBLIC,
    )
    assert candle.symbol == "BTCUSDT"
    assert candle.asset == "BTC"
    assert candle.source == DataSource.BINANCE_PUBLIC


def test_ohlcv_model_asset_extraction() -> None:
    """Asset wordt correct uit het symbool geëxtraheerd."""
    candle = OHLCV(
        symbol="ETHUSDT",
        interval=Interval.ONE_DAY,
        open_time=datetime(2026, 11, 25, 0, 0, 0, tzinfo=timezone.utc),
        open=Decimal("1600.00"),
        high=Decimal("1650.00"),
        low=Decimal("1580.00"),
        close=Decimal("1620.00"),
        volume=Decimal("1000.0"),
        close_time=datetime(2026, 11, 25, 23, 59, 59, tzinfo=timezone.utc),
        source=DataSource.BINANCE_PUBLIC,
    )
    assert candle.asset == "ETH"


def test_ohlcv_model_non_usdt_symbol() -> None:
    """Symbool zonder USDT-achtervoegsel retourneert het volledige symbool als asset."""
    candle = OHLCV(
        symbol="BTC",
        interval=Interval.ONE_HOUR,
        open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
        open=Decimal("59000.00"),
        high=Decimal("59500.00"),
        low=Decimal("58900.00"),
        close=Decimal("59200.00"),
        volume=Decimal("5.0"),
        close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
        source=DataSource.BINANCE_PUBLIC,
    )
    assert candle.asset == "BTC"


# ------------------------------------------------------------------
# Exception tests
# ------------------------------------------------------------------

def test_gateway_error_base() -> None:
    exc = GatewayError("test error", source="binance")
    assert "test error" in str(exc)
    assert exc.source == "binance"


def test_source_unavailable_error() -> None:
    exc = SourceUnavailableError("binance_public", detail="timeout")
    assert "binance_public" in str(exc)
    assert exc.detail == "timeout"


def test_rate_limit_exceeded_error() -> None:
    exc = RateLimitExceededError("binance_public", retry_after_seconds=30)
    assert "Rate-limit" in str(exc)
    assert exc.retry_after_seconds == 30


def test_invalid_data_error() -> None:
    exc = InvalidDataError("missing field", source="coingecko", row=5)
    assert "missing field" in str(exc)
    assert exc.row == 5


def test_storage_error() -> None:
    exc = StorageError("disk full", operation="insert")
    assert "disk full" in str(exc)
    assert exc.operation == "insert"


# ------------------------------------------------------------------
# Rate limiter tests
# ------------------------------------------------------------------

def test_rate_limiter_acquire_and_record() -> None:
    """Rate limiter laat requests toe tot de limiet."""
    rl = RateLimiter(
        custom_limits={
            DataSource.BINANCE_PUBLIC: {
                "max_requests_per_minute": 2,
                "max_weight_per_minute": 2,
            }
        }
    )
    for _ in range(2):
        rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)
    with pytest.raises(RateLimitExceededError):
        rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)


def test_rate_limiter_weight_exceeded() -> None:
    """Rate limiter blokkeert wanneer weight-limiet is bereikt."""
    rl = RateLimiter(
        custom_limits={
            DataSource.BINANCE_PUBLIC: {
                "max_requests_per_minute": 100,
                "max_weight_per_minute": 5,
            }
        }
    )
    rl.acquire(DataSource.BINANCE_PUBLIC, weight=3)
    rl.acquire(DataSource.BINANCE_PUBLIC, weight=2)
    with pytest.raises(RateLimitExceededError):
        rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)


def test_rate_limiter_info() -> None:
    rl = RateLimiter(
        custom_limits={
            DataSource.BINANCE_PUBLIC: {
                "max_requests_per_minute": 10,
                "max_weight_per_minute": 10,
            }
        }
    )
    rl.acquire(DataSource.BINANCE_PUBLIC, weight=2)
    info = rl.get_info(DataSource.BINANCE_PUBLIC)
    assert isinstance(info, RateLimitInfo)
    assert info.source == DataSource.BINANCE_PUBLIC
    assert info.weight_used == 2


# ------------------------------------------------------------------
# Validator tests
# ------------------------------------------------------------------

def _make_candle(
    open_time: datetime,
    symbol: str = "BTCUSDT",
    source: DataSource = DataSource.BINANCE_PUBLIC,
    interval: Interval = Interval.ONE_HOUR,
) -> OHLCV:
    return OHLCV(
        symbol=symbol,
        interval=interval,
        open_time=open_time,
        open=Decimal("59000.00"),
        high=Decimal("59500.00"),
        low=Decimal("58900.00"),
        close=Decimal("59200.00"),
        volume=Decimal("10.0"),
        close_time=open_time + timedelta(hours=1),
        source=source,
    )


def _make_null_candle(open_time: datetime) -> OHLCV:
    """Creëert een candle en zet vervolgens velden op None (omzeilt pydantic validatie voor testdoeleinden)."""
    c = _make_candle(open_time)
    object.__setattr__(c, "open", None)
    object.__setattr__(c, "high", None)
    object.__setattr__(c, "low", None)
    object.__setattr__(c, "close", None)
    object.__setattr__(c, "volume", None)
    return c


def test_validate_candles_all_valid() -> None:
    """Volledig geldige candles geven een kwaliteitsscore van 1.0."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=i)) for i in range(5)
    ]
    report = validate_candles(candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.total_candles == 5
    assert report.duplicate_timestamps == 0
    assert report.missing_intervals == []
    assert report.out_of_order_timestamps == 0
    assert report.null_values == 0
    assert report.quality_score == 1.0


def test_validate_candles_duplicates() -> None:
    """Dubbele tijdstempels worden gedetecteerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now),
        _make_candle(now),  # dubbele
    ]
    report = validate_candles(candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.duplicate_timestamps == 1
    assert report.quality_score < 1.0


def test_validate_candles_missing_intervals() -> None:
    """Ontbrekende intervallen (gaps) worden gedetecteerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    # Candle op 12:00 en 14:00, mist 13:00
    candles = [
        _make_candle(now),
        _make_candle(now + timedelta(hours=2)),
    ]
    report = validate_candles(candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert len(report.missing_intervals) == 1
    assert report.missing_intervals[0] == now + timedelta(hours=1)
    assert report.quality_score < 1.0


def test_validate_candles_out_of_order() -> None:
    """Tijdstempels niet in oplopende volgorde worden gedetecteerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=1)),
        _make_candle(now),  # uit volgorde
    ]
    report = validate_candles(candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.out_of_order_timestamps == 1
    assert report.quality_score < 1.0


def test_validate_candles_null_values() -> None:
    """Null-waarden in OHLCV-velden worden gedetecteerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_null_candle(now),
    ]
    report = validate_candles(candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.null_values == 1
    assert report.quality_score < 1.0


def test_check_freshness_fresh() -> None:
    """Recente data wordt als 'fresh' gemarkeerd."""
    now = datetime.now(timezone.utc)
    check = check_freshness(now, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is True
    assert check.age_seconds is not None
    assert check.age_seconds < 3600


def test_check_freshness_stale() -> None:
    """Oude data wordt als 'not fresh' gemarkeerd."""
    old = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    check = check_freshness(old, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is False
    assert check.age_seconds is not None
    assert check.age_seconds > 3600


def test_check_freshness_no_data() -> None:
    """Geen data betekent niet-fresh."""
    check = check_freshness(None, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is False
    assert check.age_seconds is None


# ------------------------------------------------------------------
# Store tests (SQLite, in-memory via temp db)
# ------------------------------------------------------------------

@pytest.fixture
def temp_store(tmp_path) -> Store:
    db = tmp_path / "test.db"
    return Store(db_path=str(db))


def test_store_insert_and_get(temp_store: Store) -> None:
    """OHLCV-candles kunnen worden ingevoegd en opgehaald."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=i), symbol="BTCUSDT")
        for i in range(3)
    ]
    inserted = temp_store.insert_ohlcv(candles)
    assert inserted == 3

    fetched = temp_store.get_ohlcv(
        "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC
    )
    assert len(fetched) == 3
    assert fetched[0].symbol == "BTCUSDT"
    assert fetched[0].source == DataSource.BINANCE_PUBLIC


def test_store_duplicate_ignored(temp_store: Store) -> None:
    """Dubbele candles worden bij insertie genegeerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candle = _make_candle(now, symbol="ETHUSDT")
    temp_store.insert_ohlcv([candle])
    inserted_again = temp_store.insert_ohlcv([candle])
    assert inserted_again == 0  # dubbele wordt genegeerd

    fetched = temp_store.get_ohlcv("ETHUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert len(fetched) == 1


def test_store_get_with_time_filter(temp_store: Store) -> None:
    """OHLCV kan worden gefilterd op start/end tijd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=i), symbol="SOLUSDT")
        for i in range(5)
    ]
    temp_store.insert_ohlcv(candles)

    start = now + timedelta(hours=2)
    end = now + timedelta(hours=3)
    fetched = temp_store.get_ohlcv(
        "SOLUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC,
        start_time=start, end_time=end,
    )
    assert len(fetched) == 2  # hours 2 and 3


def test_store_get_latest_open_time(temp_store: Store) -> None:
    """Laatste open_time kan worden opgehaald."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=i), symbol="DOGEUSDT")
        for i in range(3)
    ]
    temp_store.insert_ohlcv(candles)

    latest = temp_store.get_latest_open_time("DOGEUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert latest == now + timedelta(hours=2)


def test_store_latest_none_when_empty(temp_store: Store) -> None:
    """Geen data retourneert None voor latest_open_time."""
    latest = temp_store.get_latest_open_time("BTCUSDT", Interval.ONE_DAY, DataSource.BINANCE_PUBLIC)
    assert latest is None


def test_store_stats(temp_store: Store) -> None:
    """Opslagstatistieken worden correct geretourneerd."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candles = [
        _make_candle(now + timedelta(hours=i), symbol="BTCUSDT", source=DataSource.BINANCE_PUBLIC)
        for i in range(3)
    ]
    temp_store.insert_ohlcv(candles)

    stats = temp_store.get_stats()
    assert stats.total_rows == 3
    assert "BTCUSDT" in stats.symbols
    assert "1h" in stats.intervals
    assert DataSource.BINANCE_PUBLIC.value in stats.sources
    assert stats.database_size_bytes >= 0


def test_store_record_and_retrieve_freshness(temp_store: Store) -> None:
    """Freshness-check kan worden opgeslagen."""
    now = datetime.now(timezone.utc)
    check = FreshnessCheck(
        symbol="BTCUSDT",
        interval=Interval.ONE_HOUR,
        source=DataSource.BINANCE_PUBLIC,
        last_open_time=now,
        age_seconds=30.0,
        is_fresh=True,
        max_age_seconds=3600,
    )
    temp_store.record_freshness(check)
    # Moet zonder fout sluiten


def test_store_record_quality_report(temp_store: Store) -> None:
    """Kwaliteitsrapport kan worden opgeslagen."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    report = DataQualityReport(
        symbol="BTCUSDT",
        interval=Interval.ONE_HOUR,
        source=DataSource.BINANCE_PUBLIC,
        total_candles=10,
        duplicate_timestamps=0,
        missing_intervals=[],
        out_of_order_timestamps=0,
        null_values=0,
        quality_score=1.0,
    )
    temp_store.record_quality_report(report)
    # Moet zonder fout sluiten


def test_store_database_size_mb(temp_store: Store) -> None:
    """Databasegrootte in MB kan worden opgehaald."""
    size_mb = temp_store.get_database_size_mb()
    assert size_mb >= 0.0


def test_store_row_count(temp_store: Store) -> None:
    """Rijentelling werkt."""
    assert temp_store.get_row_count() == 0
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candle = _make_candle(now, symbol="BTCUSDT")
    temp_store.insert_ohlcv([candle])
    assert temp_store.get_row_count() == 1


# ------------------------------------------------------------------
# Cache tests
# ------------------------------------------------------------------

def test_cache_set_and_get() -> None:
    c = Cache(default_ttl_seconds=60)
    c.set("key1", {"value": 42})
    assert c.get("key1") == {"value": 42}


def test_cache_expiry() -> None:
    c = Cache(default_ttl_seconds=0)  # direct verlopen
    c.set("key1", "value")
    assert c.get("key1") is None


def test_cache_delete_and_clear() -> None:
    c = Cache(default_ttl_seconds=60)
    c.set("a", 1)
    c.set("b", 2)
    c.delete("a")
    assert c.get("a") is None
    assert c.get("b") == 2
    c.clear()
    assert c.get("b") is None


def test_cache_size() -> None:
    c = Cache(default_ttl_seconds=60)
    c.set("x", 1)
    assert c.size() == 1


# ------------------------------------------------------------------
# Gateway error handling tests (without network)
# ------------------------------------------------------------------

def test_gateway_rate_limit_exceeded_without_network() -> None:
    """Rate limiter blokkeert wanneer de limiet is bereikt (getest direct)."""
    rl = RateLimiter(
        custom_limits={
            DataSource.BINANCE_PUBLIC: {
                "max_requests_per_minute": 1,
                "max_weight_per_minute": 1,
            }
        }
    )
    # Eerste request slaagt
    rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)
    # Tweede moet falen omdat rate-limit (1 req/min) is bereikt
    with pytest.raises(RateLimitExceededError):
        rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)


def test_gateway_check_storage_limits() -> None:
    """Storage-limietcontrole werkt."""
    store = Store(db_path=":memory:")
    gateway = DataGateway(store=store)
    result = gateway.check_storage_limits(max_db_size_mb=80.0)
    assert result["within_limit"] is True
    assert result["database_size_mb"] >= 0
    assert result["row_count"] == 0


__all__ = []
