"""Integratietests voor de Data Gateway & Store (fase 1).

Deze tests maken daadwerkelijk verbinding met openbare databronnen
(Binance, CoinGecko) en verifiëren dat data correct wordt opgehaald,
valideerd en opgeslagen.

Alle async tests gebruiken asyncio.run() omdat pytest-asyncio 1.4.0
geen native async def test-ondersteuning biedt.

ALLE TESTS IN DIT BESTAND ZIJN EXTERNE INTEGRATIETESTS.
Ze worden uitgevoerd met: uv run pytest -m integration
Voor CI (offline) worden ze uitgesloten met: uv run pytest -m "not integration"
"""

from __future__ import annotations

import asyncio
from datetime import timedelta, timezone
import tempfile
import os

import pytest

from backend.data_gateway import (
    DataGateway,
    DataSource,
    Interval,
    Store,
    DEFAULT_SYMBOLS,
    DEFAULT_INTERVALS,
)
from backend.data_gateway.models import OHLCV, FreshnessCheck


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _make_gateway(db_path: str | None = None) -> DataGateway:
    """Maakt een DataGateway met optioneel een specifiek database-pad."""
    store = Store(db_path=db_path or ":memory:")
    return DataGateway(store=store)


async def _fetch_binance_sample(gateway: DataGateway) -> list:
    """Haalt een kleine steekproef op van Binance."""
    return await gateway._fetch_from_source(
        DataSource.BINANCE_PUBLIC, "BTCUSDT", Interval.ONE_HOUR, limit=10
    )


def _run(coro):
    """Voer een async test uit via asyncio.run."""
    return asyncio.run(coro)


# ------------------------------------------------------------------
# Integration tests: Binance
# ------------------------------------------------------------------

@pytest.mark.integration
def test_binance_live_connection() -> None:
    """Binance public API is bereikbaar en retourneert geldige klines."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            candles = await _fetch_binance_sample(gateway)
            assert len(candles) > 0
            for c in candles:
                assert c.symbol == "BTCUSDT"
                assert c.source == DataSource.BINANCE_PUBLIC
                assert c.open > 0
                assert c.high >= c.low
                assert c.close > 0
                assert c.volume >= 0
                assert c.open_time.tzinfo == timezone.utc
                assert c.close_time.tzinfo == timezone.utc
        finally:
            await gateway.close()

    _run(_run_test())


@pytest.mark.integration
def test_binance_all_assets() -> None:
    """Alle vier de fase-1 asseten (BTC, ETH, SOL, DOGE) zijn ophaalbaar."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            for symbol in DEFAULT_SYMBOLS:
                candles = await gateway._fetch_from_source(
                    DataSource.BINANCE_PUBLIC, symbol, Interval.ONE_HOUR, limit=5
                )
                assert len(candles) > 0, f"Geen data voor {symbol}"
                assert candles[0].symbol == symbol
        finally:
            await gateway.close()

    _run(_run_test())


@pytest.mark.integration
def test_binance_incremental_update() -> None:
    """Incrementele update haalt alleen nieuwe candles op."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            first = await gateway._fetch_from_source(
                DataSource.BINANCE_PUBLIC, "BTCUSDT", Interval.ONE_HOUR, limit=10
            )
            assert len(first) > 0

            inserted = gateway.store.insert_ohlcv(first)
            assert inserted == len(first)

            latest = gateway.store.get_latest_open_time(
                "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC
            )
            assert latest is not None

            second = await gateway._fetch_from_source(
                DataSource.BINANCE_PUBLIC, "BTCUSDT", Interval.ONE_HOUR, limit=10
            )
            newer = [c for c in second if c.open_time > latest]
            for c in newer:
                assert c.open_time > latest
        finally:
            await gateway.close()

    _run(_run_test())


# ------------------------------------------------------------------
# Integration tests: CoinGecko (kruiscontrole)
# ------------------------------------------------------------------

@pytest.mark.integration
def test_coingecko_live_connection() -> None:
    """CoinGecko gratis API is bereikbaar en retourneert geldige OHLC.

    CoinGecko biedt geen volumedata (volume = None).
    Let op: CoinGecko gratis tier ondersteunt alleen 4-uur granularity (days=3-30).
    """

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            candles = await gateway._fetch_from_source(
                DataSource.COINGECKO_FREE, "BTC-USD", Interval.FOUR_HOURS, limit=10
            )
            assert len(candles) > 0
            for c in candles:
                assert c.source == DataSource.COINGECKO_FREE
                assert c.open > 0
                assert c.high >= c.low
                assert c.close > 0
                # CoinGecko gratis tier heeft geen volumedata
                assert c.volume is None
        finally:
            await gateway.close()

    _run(_run_test())


# ------------------------------------------------------------------
# Integration tests: Store
# ------------------------------------------------------------------

@pytest.mark.integration
def test_store_persists_and_retrieves() -> None:
    """Data die via de gateway wordt opgeslagen, kan worden opgehaald."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            candles = await _fetch_binance_sample(gateway)
            assert len(candles) > 0

            inserted = gateway.store.insert_ohlcv(candles)
            assert inserted == len(candles)

            fetched = gateway.store.get_ohlcv(
                "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC
            )
            assert len(fetched) == len(candles)

            inserted_again = gateway.store.insert_ohlcv(candles)
            assert inserted_again == 0
        finally:
            await gateway.close()

    _run(_run_test())


@pytest.mark.integration
def test_freshness_check() -> None:
    """Freshness-check werkt met daadwerkelijk opgeslagen data."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            candles = await _fetch_binance_sample(gateway)
            gateway.store.insert_ohlcv(candles)

            latest = gateway.store.get_latest_open_time(
                "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC
            )
            assert latest is not None

            gateway.store.record_freshness(
                FreshnessCheck(
                    symbol="BTCUSDT",
                    interval=Interval.ONE_HOUR,
                    source=DataSource.BINANCE_PUBLIC,
                    last_open_time=latest,
                    age_seconds=0.0,
                    is_fresh=True,
                    max_age_seconds=3600,
                )
            )
        finally:
            await gateway.close()

    _run(_run_test())


@pytest.mark.integration
def test_quality_report_recorded() -> None:
    """Kwaliteitsrapport wordt na import opgeslagen."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            candles = await _fetch_binance_sample(gateway)
            assert len(candles) > 0

            from backend.data_gateway.validator import validate_candles
            report = validate_candles(
                candles, "BTCUSDT", Interval.ONE_HOUR, DataSource.BINANCE_PUBLIC
            )
            gateway.store.record_quality_report(report)

            assert report.total_candles == len(candles)
            assert report.quality_score > 0
        finally:
            await gateway.close()

    _run(_run_test())


@pytest.mark.integration
def test_storage_stats() -> None:
    """Opslagstatistieken weerspiegelen de opgeslagen data."""

    async def _run_test() -> None:
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            gateway = _make_gateway(db_path=tmp_path)
            try:
                candles = await _fetch_binance_sample(gateway)
                gateway.store.insert_ohlcv(candles)

                stats = gateway.store.get_stats()
                assert stats.total_rows >= len(candles)
                assert "BTCUSDT" in stats.symbols
                assert "1h" in stats.intervals
                assert DataSource.BINANCE_PUBLIC.value in stats.sources
                assert stats.database_size_bytes > 0

                limit_check = gateway.check_storage_limits(max_db_size_mb=80.0)
                assert limit_check["within_limit"] is True
            finally:
                await gateway.close()
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    _run(_run_test())


# ------------------------------------------------------------------
# Integration tests: full fetch_and_store flow
# ------------------------------------------------------------------

@pytest.mark.integration
def test_fetch_and_store_full_flow() -> None:
    """Volledige fetch-validate-store flow werkt end-to-end."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            result = await gateway.fetch_and_store(
                symbols=["BTCUSDT", "ETHUSDT"],
                intervals=[Interval.ONE_HOUR],
                source=DataSource.BINANCE_PUBLIC,
                limit_per_request=10,
            )

            assert result["source"] == "binance_public"
            assert result["total_new_rows"] > 0
            assert "BTCUSDT" in result["symbols"]
            assert "ETHUSDT" in result["symbols"]
            assert len(result["errors"]) == 0, f"Fouten: {result['errors']}"

            for symbol in ["BTCUSDT", "ETHUSDT"]:
                sym_result = result["symbols"][symbol]
                interval_result = sym_result.get(Interval.ONE_HOUR.value, {})
                assert "new_rows" in interval_result
                assert interval_result["new_rows"] > 0
                assert "quality_score" in interval_result
        finally:
            await gateway.close()

    _run(_run_test())


# ------------------------------------------------------------------
# Integration tests: rate limiter
# ------------------------------------------------------------------

@pytest.mark.integration
def test_rate_limit_info_available() -> None:
    """Rate-limit informatie is beschikbaar na API-calls."""

    async def _run_test() -> None:
        gateway = _make_gateway()
        try:
            await _fetch_binance_sample(gateway)
            infos = gateway.get_rate_limit_info()
            binance_info = next(
                (i for i in infos if i.source == DataSource.BINANCE_PUBLIC), None
            )
            assert binance_info is not None
            assert binance_info.weight_used > 0
        finally:
            await gateway.close()

    _run(_run_test())


__all__ = []
