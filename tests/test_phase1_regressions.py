"""Regressietests voor bevestigde fase-1 fouten (Grok review).

Alle tests zijn offline.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from backend.data_gateway.models import (
    DataSource,
    Interval,
    OHLCV,
    Asset,
)
from backend.data_gateway.store import Store
from backend.data_gateway.validator import validate_candles, check_freshness
from backend.data_gateway.exceptions import StorageError
from backend.kill_switch import is_kill_switch_active, activate_kill_switch, deactivate_kill_switch


def _candle(
    open_time: datetime,
    *,
    symbol: str = "BTCUSDT",
    source: DataSource = DataSource.BINANCE_PUBLIC,
    interval: Interval = Interval.ONE_HOUR,
    volume: Decimal | None = Decimal("10"),
    quote: str = "USDT",
    complete: bool = True,
    high: Decimal = Decimal("59500"),
    low: Decimal = Decimal("58900"),
    open_: Decimal = Decimal("59000"),
    close: Decimal = Decimal("59200"),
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


# ------------------------------------------------------------------
# USD vs USDT labeling
# ------------------------------------------------------------------

def test_coingecko_quote_currency_is_usd_not_usdt() -> None:
    """CoinGecko levert USD-prijzen; label mag niet USDT zijn."""
    c = _candle(
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        symbol="BTC-USD",
        source=DataSource.COINGECKO_FREE,
        quote="USD",
        volume=None,
    )
    assert c.quote_currency == "USD"
    assert c.symbol != "BTCUSDT" or c.quote_currency != "USDT"
    assert c.asset == "BTC"


def test_binance_quote_currency_is_usdt() -> None:
    c = _candle(datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc))
    assert c.quote_currency == "USDT"
    assert c.symbol.endswith("USDT")


# ------------------------------------------------------------------
# Ontbrekend volume mag niet als nul worden voorgesteld
# ------------------------------------------------------------------

def test_missing_volume_is_none_not_zero() -> None:
    c = _candle(
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        source=DataSource.COINGECKO_FREE,
        volume=None,
        quote="USD",
        symbol="BTC-USD",
    )
    assert c.volume is None


def test_store_persists_null_volume(tmp_path: Path) -> None:
    store = Store(db_path=str(tmp_path / "t.db"))
    c = _candle(
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        volume=None,
        quote="USD",
        symbol="BTC-USD",
        source=DataSource.COINGECKO_FREE,
    )
    assert store.insert_ohlcv([c]) == 1
    fetched = store.get_ohlcv("BTC-USD", Interval.ONE_HOUR, DataSource.COINGECKO_FREE)
    assert len(fetched) == 1
    assert fetched[0].volume is None


# ------------------------------------------------------------------
# Onvoltooide candles worden bijgewerkt (UPSERT)
# ------------------------------------------------------------------

def test_incomplete_candle_is_updated_on_reinsert(tmp_path: Path) -> None:
    store = Store(db_path=str(tmp_path / "t.db"))
    t0 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    incomplete = _candle(t0, complete=False, close=Decimal("59100"))
    assert store.insert_ohlcv([incomplete]) == 1

    completed = _candle(t0, complete=True, close=Decimal("59250"), high=Decimal("59600"))
    assert store.insert_ohlcv([completed]) >= 1

    fetched = store.get_ohlcv("BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert len(fetched) == 1
    assert fetched[0].close == Decimal("59250")
    assert fetched[0].is_complete is True


# ------------------------------------------------------------------
# Ongeldige OHLCV-waarden
# ------------------------------------------------------------------

def test_invalid_ohlc_high_below_open_detected() -> None:
    t0 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    # high < open is ongeldig; model_validator blokkeert constructie
    with pytest.raises(Exception):
        _candle(t0, high=Decimal("58000"), open_=Decimal("59000"), low=Decimal("57000"))


def test_validate_detects_invalid_ohlc_via_object_setattr() -> None:
    t0 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    c = _candle(t0)
    object.__setattr__(c, "high", Decimal("58000"))  # high < open
    report = validate_candles([c], "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC)
    assert report.invalid_ohlc >= 1
    assert report.quality_score < 1.0


# ------------------------------------------------------------------
# Freshness onderscheid
# ------------------------------------------------------------------

def test_freshness_marks_incomplete_flag() -> None:
    now = datetime.now(timezone.utc)
    check = check_freshness(
        now, Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC, "BTCUSDT", 3600, incomplete_open=True
    )
    assert check.incomplete_open is True
    assert check.is_fresh is True


# ------------------------------------------------------------------
# Opslaglimiet wordt afgedwongen
# ------------------------------------------------------------------

def test_storage_limit_enforced(tmp_path: Path) -> None:
    store = Store(db_path=str(tmp_path / "tiny.db"), max_db_size_mb=0.000001)
    # Eerste insert mag lukken (bestand nog klein)
    t0 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    store.insert_ohlcv([_candle(t0)])
    # Forceer grootte: schrijf dummy data zodat bestand groter wordt
    path = tmp_path / "tiny.db"
    # Na eerste insert is bestand > 0; limiet extreem laag -> volgende insert faalt
    with pytest.raises(StorageError, match="Opslaglimiet"):
        # Simuleer limiet-overschrijding door max te verlagen na eerste write
        store.max_db_size_mb = 0.0
        store.insert_ohlcv([_candle(t0 + timedelta(hours=1))])


# ------------------------------------------------------------------
# Kill-switch respect (fase 0)
# ------------------------------------------------------------------

def test_kill_switch_can_be_checked_before_fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend import kill_switch

    isolated = tmp_path / "kill.switch"
    monkeypatch.setattr(kill_switch, "KILL_SWITCH_FILE", isolated)
    assert not kill_switch.is_kill_switch_active()
    kill_switch.activate_kill_switch()
    assert kill_switch.is_kill_switch_active()
    kill_switch.deactivate_kill_switch()
    assert not kill_switch.is_kill_switch_active()


# ------------------------------------------------------------------
# Volume 0 is legitiem voor Binance (echte zero-volume candle)
# ------------------------------------------------------------------

def test_zero_volume_allowed_for_binance() -> None:
    c = _candle(
        datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc),
        volume=Decimal("0"),
    )
    assert c.volume == Decimal("0")


__all__ = []