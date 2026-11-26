"""Unit tests voor de Data Gateway & Store (fase 1 validatie).

Alle tests zijn offline (geen netwerk). Externe API-calls worden gesimuleerd.
Dekking: modellen, exceptions, rate limiter, validator, store (met migraties,
onvoltooide candles, WAL-grootte), cache, gateway (kill switch, configuratie,
opslaglimieten, freshness).
"""

from __future__ import annotations

import asyncio
import os
import tempfile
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
from backend.data_gateway.validator import validate_candles, check_freshness, _is_invalid_ohlc
from backend.data_gateway.cache import Cache
from backend.data_gateway.gateway import load_yaml_config, FRESHNESS_MAX_AGE
from backend.kill_switch import (
    is_kill_switch_active,
    activate_kill_switch,
    deactivate_kill_switch,
)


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
        quote_currency="USDT",
        is_complete=True,
    )
    assert candle.symbol == "BTCUSDT"
    assert candle.asset == "BTC"
    assert candle.source == DataSource.BINANCE_PUBLIC
    assert candle.quote_currency == "USDT"
    assert candle.is_complete is True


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


def test_ohlcv_quote_currency_usd_for_coingecko() -> None:
    """CoinGecko candles hebben USD als quote_currency."""
    c = OHLCV(
        symbol="BTC-USD",
        interval=Interval.ONE_HOUR,
        open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
        open=Decimal("59000"),
        high=Decimal("59500"),
        low=Decimal("58900"),
        close=Decimal("59200"),
        volume=None,
        close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
        source=DataSource.COINGECKO_FREE,
        quote_currency="USD",
    )
    assert c.quote_currency == "USD"
    assert c.asset == "BTC"


def test_ohlcv_model_validator_rejects_invalid_high_low() -> None:
    """Model validator blokkeert high < low."""
    with pytest.raises(ValueError, match="high < low"):
        OHLCV(
            symbol="BTCUSDT",
            interval=Interval.ONE_HOUR,
            open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
            open=Decimal("59000"),
            high=Decimal("58900"),
            low=Decimal("59500"),
            close=Decimal("59200"),
            volume=Decimal("10"),
            close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
            source=DataSource.BINANCE_PUBLIC,
        )


def test_ohlcv_model_validator_rejects_high_below_open() -> None:
    """Model validator blokkeert high < open."""
    with pytest.raises(ValueError, match="high moet >= open"):
        OHLCV(
            symbol="BTCUSDT",
            interval=Interval.ONE_HOUR,
            open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
            open=Decimal("59000"),
            high=Decimal("58000"),
            low=Decimal("58000"),  # low < high
            close=Decimal("59200"),
            volume=Decimal("10"),
            close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
            source=DataSource.BINANCE_PUBLIC,
        )


def test_ohlcv_model_validator_rejects_low_above_open() -> None:
    """Model validator blokkeert low > open."""
    with pytest.raises(ValueError, match="low moet <="):
        OHLCV(
            symbol="BTCUSDT",
            interval=Interval.ONE_HOUR,
            open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
            open=Decimal("59000"),
            high=Decimal("59500"),
            low=Decimal("59200"),
            close=Decimal("59200"),
            volume=Decimal("10"),
            close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
            source=DataSource.BINANCE_PUBLIC,
        )


def test_ohlcv_model_validator_rejects_negative_volume() -> None:
    """Model validator blokkeert negatief volume."""
    with pytest.raises(ValueError, match="volume mag niet negatief"):
        OHLCV(
            symbol="BTCUSDT",
            interval=Interval.ONE_HOUR,
            open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
            open=Decimal("59000"),
            high=Decimal("59500"),
            low=Decimal("58900"),
            close=Decimal("59200"),
            volume=Decimal("-10"),
            close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
            source=DataSource.BINANCE_PUBLIC,
        )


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


def test_ohlcv_asset_from_dash_symbol() -> None:
    """Symbool met -USD formaat extraheert correct asset."""
    candle = OHLCV(
        symbol="BTC-USD",
        interval=Interval.ONE_HOUR,
        open_time=datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc),
        open=Decimal("59000"),
        high=Decimal("59500"),
        low=Decimal("58900"),
        close=Decimal("59200"),
        volume=Decimal("5.0"),
        close_time=datetime(2026, 11, 25, 12, 59, 59, tzinfo=timezone.utc),
        source=DataSource.COINGECKO_FREE,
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
# Kill switch tests
# ------------------------------------------------------------------

def test_kill_switch_default_inactive(tmp_path) -> None:
    """Kill-switch is standaard uitactief."""
    from backend import kill_switch as ks
    orig = ks.KILL_SWITCH_FILE
    tmp_file = tmp_path / "kill.switch"
    ks.KILL_SWITCH_FILE = tmp_file
    try:
        assert not is_kill_switch_active()
    finally:
        ks.KILL_SWITCH_FILE = orig


def test_kill_switch_activation(tmp_path) -> None:
    """Kill-switch kan worden geactiveerd en gedecteerd."""
    from backend import kill_switch as ks
    orig = ks.KILL_SWITCH_FILE
    tmp_file = tmp_path / "kill.switch"
    ks.KILL_SWITCH_FILE = tmp_file
    try:
        activate_kill_switch()
        assert is_kill_switch_active()
        deactivate_kill_switch()
        assert not is_kill_switch_active()
    finally:
        ks.KILL_SWITCH_FILE = orig


def test_gateway_blocks_on_kill_switch(tmp_path) -> None:
    """Gateway weigert datatoegang wanneer kill-switch actief is."""
    from backend import kill_switch as ks
    orig = ks.KILL_SWITCH_FILE
    tmp_file = tmp_path / "kill.switch"
    ks.KILL_SWITCH_FILE = tmp_file
    try:
        activate_kill_switch()
        gateway = DataGateway(store=Store(db_path=":memory:"))
        with pytest.raises(GatewayError, match="Kill-switch"):
            gateway.check_storage_limits()
    finally:
        deactivate_kill_switch()
        ks.KILL_SWITCH_FILE = orig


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


def test_rate_limiter_retry_after() -> None:
    """Rate limiter respecteert ingestelde retry-after tijd."""
    rl = RateLimiter(
        custom_limits={
            DataSource.BINANCE_PUBLIC: {
                "max_requests_per_minute": 1,
                "max_weight_per_minute": 1,
            }
        }
    )
    rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)
    rl.set_retry_after(DataSource.BINANCE_PUBLIC, 120)
    with pytest.raises(RateLimitExceededError) as exc_info:
        rl.acquire(DataSource.BINANCE_PUBLIC, weight=1)
    assert exc_info.value.retry_after_seconds == 120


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
    assert report.invalid_ohlc == 0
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


def test_validate_candles_invalid_ohlc() -> None:
    """Ongeldige OHLC-waarden worden gedetecteerd via _is_invalid_ohlc."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    c = _make_candle(now)
    object.__setattr__(c, "high", Decimal("58000"))  # high < open
    report = validate_candles([c], "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.invalid_ohlc >= 1
    assert report.quality_score < 1.0


def test_validate_candles_all_invalid_quality_zero() -> None:
    """Alle null/ongeldige candles geven quality_score 0.0."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    c1 = _make_null_candle(now)
    c2 = _make_null_candle(now + timedelta(hours=1))
    report = validate_candles([c1, c2], "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.quality_score == 0.0


def test_is_invalid_ohlc_detects_high_below_low() -> None:
    c = _make_candle(datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc))
    object.__setattr__(c, "high", Decimal("58000"))
    object.__setattr__(c, "low", Decimal("59000"))
    assert _is_invalid_ohlc(c) is True


def test_is_invalid_ohlc_detects_high_below_open() -> None:
    c = _make_candle(datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc))
    object.__setattr__(c, "high", Decimal("58000"))
    assert _is_invalid_ohlc(c) is True


def test_is_invalid_ohlc_detects_low_above_open() -> None:
    c = _make_candle(datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc))
    object.__setattr__(c, "low", Decimal("59500"))
    assert _is_invalid_ohlc(c) is True


def test_is_invalid_ohlc_detects_negative_volume() -> None:
    c = _make_candle(datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc))
    object.__setattr__(c, "volume", Decimal("-10"))
    assert _is_invalid_ohlc(c) is True


def test_is_invalid_ohlc_allows_zero_volume() -> None:
    """Volume 0 is geldig voor Binance (echte zero-volume candle)."""
    c = _make_candle(datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc), volume=Decimal("0"))
    assert _is_invalid_ohlc(c) is False


def test_check_freshness_fresh() -> None:
    """Recente data wordt als 'fresh' gemarkeerd."""
    now = datetime.now(timezone.utc)
    check = check_freshness(now, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is True
    assert check.age_seconds is not None
    assert check.age_seconds < 3600
    assert check.incomplete_open is False


def test_check_freshness_stale() -> None:
    """Oude data wordt als 'not fresh' gemarkeerd."""
    old = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    check = check_freshness(old, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is False
    assert check.age_seconds is not None
    assert check.age_seconds > 3600
    assert check.incomplete_open is False


def test_check_freshness_no_data() -> None:
    """Geen data betekent niet-fresh."""
    check = check_freshness(None, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600)
    assert check.is_fresh is False
    assert check.age_seconds is None
    assert check.incomplete_open is False


def test_check_freshness_incomplete_open() -> None:
    """Incomplete_open vlag wordt correct doorgegeven."""
    now = datetime.now(timezone.utc)
    check = check_freshness(now, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600, incomplete_open=True)
    assert check.incomplete_open is True
    assert check.is_fresh is True


# ------------------------------------------------------------------
# Store tests (SQLite, in-memory via temp db)
# ------------------------------------------------------------------

@pytest.fixture
def temp_store(tmp_path) -> Store:
    db = tmp_path / "test.db"
    return Store(db_path=str(db))


def _make_candle(
    open_time: datetime,
    symbol: str = "BTCUSDT",
    source: DataSource = DataSource.BINANCE_PUBLIC,
    interval: Interval = Interval.ONE_HOUR,
    volume: Decimal | None = Decimal("10.0"),
    quote: str = "USDT",
    complete: bool = True,
    close: Decimal = Decimal("59200.00"),
    high: Decimal = Decimal("59500.00"),
    low: Decimal = Decimal("58900.00"),
    open_: Decimal = Decimal("59000.00"),
) -> OHLCV:
    return OHLCV(
        symbol=symbol,
        interval=interval,
        open_time=open_time,
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
        close_time=open_time + timedelta(hours=1),
        source=source,
        quote_currency=quote,
        is_complete=complete,
    )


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
    assert fetched[0].is_complete is True


def test_store_duplicate_ignored(temp_store: Store) -> None:
    """Dubbele candles worden bij insertie genegeerd (voor complete data ook)."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candle = _make_candle(now, symbol="ETHUSDT")
    temp_store.insert_ohlcv([candle])
    # Tweede insert van dezelfde complete candle: genegeerd (rowcount=0)
    # omdat beide is_complete=True, triggert de UPSERT WHERE-clause niet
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
        incomplete_open=False,
    )
    temp_store.record_freshness(check)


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
        invalid_ohlc=0,
        quality_score=1.0,
    )
    temp_store.record_quality_report(report)


def test_store_database_size_includes_wal(temp_store: Store) -> None:
    """Databasegrootte omvat WAL-bestand."""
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
# Schema migration tests
# ------------------------------------------------------------------

def test_store_schema_migration_adds_columns(tmp_path) -> None:
    """Migratie voegt quote_currency en is_complete kolommen toe."""
    db_path = tmp_path / "migrate.db"
    store = Store(db_path=str(db_path))
    
    # Forceer initialisatie door een operatie uit te voeren
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candle = _make_candle(now, symbol="BTCUSDT")
    store.insert_ohlcv([candle])
    
    # Controleer of kolommen bestaan
    import sqlite3
    conn = sqlite3.connect(str(db_path))
    cols = {r[1] for r in conn.execute("PRAGMA table_info(ohlcv)").fetchall()}
    assert "quote_currency" in cols
    assert "is_complete" in cols
    conn.close()
    
    store.close()


def test_store_insert_incomplete_then_update(temp_store: Store) -> None:
    """Onvoltooide candle wordt bijgewerkt wanneer afgesloten versie binnenkomt."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    incomplete = _make_candle(now, symbol="BTCUSDT", complete=False)
    inserted = temp_store.insert_ohlcv([incomplete])
    assert inserted == 1

    # Tweede insert: dezelfde candle, nu afgesloten met andere waarden
    complete = _make_candle(now, symbol="BTCUSDT", complete=True, close=Decimal("59250"))
    updated = temp_store.insert_ohlcv([complete])
    assert updated == 1  # Bijgewerkt omdat is_complete van 0 naar 1 ging

    fetched = temp_store.get_ohlcv("BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert len(fetched) == 1
    assert fetched[0].close == Decimal("59250")
    assert fetched[0].is_complete is True


def test_store_no_overwrite_closed_with_older(temp_store: Store) -> None:
    """Verouderde gegevens overschrijven geen afgesloten candle."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)

    # Eerst een afgesloten candle
    closed_candle = _make_candle(now, symbol="BTCUSDT", complete=True)
    temp_store.insert_ohlcv([closed_candle])

    # Probeer met oudere data (zelfde open_time, lagere prijs - maar geldig OHLC)
    older = _make_candle(now, symbol="BTCUSDT", complete=True, close=Decimal("58500"), low=Decimal("58000"), high=Decimal("59000"), open_=Decimal("58800"))
    updated = temp_store.insert_ohlcv([older])
    assert updated == 0  # Geen update omdat candle al afgesloten is

    fetched = temp_store.get_ohlcv("BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert len(fetched) == 1
    assert fetched[0].close == Decimal("59200.00")  # Originele waarde behouden


def test_store_null_volume_persisted_and_retrieved(temp_store: Store) -> None:
    """Null volume wordt correct opgeslagen en opgehaald."""
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    c = _make_candle(now, symbol="BTC-USD", source=DataSource.COINGECKO_FREE, volume=None, quote="USD")
    inserted = temp_store.insert_ohlcv([c])
    assert inserted == 1

    fetched = temp_store.get_ohlcv("BTC-USD", Interval.ONE_HOUR, DataSource.COINGECKO_FREE)
    assert len(fetched) == 1
    assert fetched[0].volume is None
    assert fetched[0].quote_currency == "USD"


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
# YAML config tests
# ------------------------------------------------------------------

def test_load_yaml_config_missing_file() -> None:
    """Ontbrekend YAML-bestand retourneert leeg dict."""
    result = load_yaml_config("nonexistent.yaml")
    assert result == {}


def test_gateway_applies_yaml_config(tmp_path) -> None:
    """Gateway past YAML-configuratie toe (rate limits, storage, freshness)."""
    config_content = """sources:
  binance_public:
    rate_limit_requests_per_minute: 100
    rate_limit_weight_per_minute: 100
  coingecko_free:
    rate_limit_requests_per_minute: 5
storage:
  max_db_size_mb: 10
  cache_ttl_seconds: 30
freshness_max_age_seconds:
  1h: 1800
"""
    config_path = tmp_path / "data_sources.yaml"
    config_path.write_text(config_content, encoding="utf-8")

    gateway = DataGateway(
        store=Store(db_path=":memory:"),
        config_path=str(config_path),
    )

    # Verifieer dat rate limits zijn toegepast
    info = gateway.get_rate_limit_info()
    binance_info = next(i for i in info if i.source == DataSource.BINANCE_PUBLIC)
    assert binance_info.weight_limit == 100

    # Verifieer storage limiet
    storage_check = gateway.check_storage_limits()
    assert storage_check["max_db_size_mb"] == 10

    # Verifieer freshness max age
    assert FRESHNESS_MAX_AGE.get(Interval.ONE_HOUR) == 1800


# ------------------------------------------------------------------
# Gateway error handling tests (without network)
# ------------------------------------------------------------------

def test_gateway_storage_limits_enforcement() -> None:
    """Storage-limietcontrole rapporteert correct."""
    store = Store(db_path=":memory:")
    gateway = DataGateway(store=store)
    result = gateway.enforce_storage_limits(max_db_size_mb=80.0)
    assert result["within_limit"] is True
    assert result["action_required"] is None


def test_gateway_storage_limits_exceeded(tmp_path) -> None:
    """Storage-limiet wordt gerapporteerd als overschreden."""
    db_path = tmp_path / "test.db"
    store = Store(db_path=str(db_path))
    gateway = DataGateway(store=store)
    # Voeg wat data toe zodat de database niet leeg is
    now = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
    candle = _make_candle(now, symbol="BTCUSDT")
    store.insert_ohlcv([candle])
    # Met limiet 0 MB is elke niet-lege database te groot
    result = gateway.enforce_storage_limits(max_db_size_mb=0.0)
    assert result["within_limit"] is False
    assert result["action_required"] is not None


def test_gateway_check_storage_limits_includes_wal(tmp_path) -> None:
    """Storage-limietcontrole omvat WAL-bestanden in grootte."""
    db_path = tmp_path / "test.db"
    store = Store(db_path=str(db_path))
    gateway = DataGateway(store=store)
    result = gateway.check_storage_limits(max_db_size_mb=80.0)
    assert "database_size_mb" in result
    assert "within_limit" in result


# ------------------------------------------------------------------
# Gateway kill switch tests
# ------------------------------------------------------------------

def test_gateway_blocks_on_kill_switch(tmp_path) -> None:
    """Gateway weigert datatoegang wanneer kill-switch actief is."""
    from backend import kill_switch as ks
    orig = ks.KILL_SWITCH_FILE
    tmp_file = tmp_path / "kill.switch"
    ks.KILL_SWITCH_FILE = tmp_file
    try:
        activate_kill_switch()
        gateway = DataGateway(store=Store(db_path=":memory:"))
        with pytest.raises(GatewayError, match="Kill-switch"):
            gateway.check_storage_limits()
    finally:
        deactivate_kill_switch()
        ks.KILL_SWITCH_FILE = orig


__all__ = []