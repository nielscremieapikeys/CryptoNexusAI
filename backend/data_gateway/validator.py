"""Datakwaliteitsvalidatie: dubbele, ontbrekende en ongeldige gegevens detecteren.

Geen externe dependencies. Werkt op lijsten van OHLCV-objecten.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .models import DataQualityReport, Interval, OHLCV, DataSource, FreshnessCheck


def _interval_timedelta(interval: Interval) -> timedelta:
    mapping = {
        Interval.ONE_MINUTE: timedelta(minutes=1),
        Interval.FIVE_MINUTES: timedelta(minutes=5),
        Interval.FIFTEEN_MINUTES: timedelta(minutes=15),
        Interval.ONE_HOUR: timedelta(hours=1),
        Interval.FOUR_HOURS: timedelta(hours=4),
        Interval.ONE_DAY: timedelta(days=1),
    }
    return mapping[interval]


def _is_invalid_ohlc(candle: OHLCV) -> bool:
    """Controleert high/low-consistentie en positieve prijzen."""
    if candle.open is None or candle.high is None or candle.low is None or candle.close is None:
        return True
    if candle.open <= 0 or candle.high <= 0 or candle.low <= 0 or candle.close <= 0:
        return True
    if candle.high < candle.low:
        return True
    # high moet >= max(open, close); low <= min(open, close)
    if candle.high < candle.open or candle.high < candle.close:
        return True
    if candle.low > candle.open or candle.low > candle.close:
        return True
    if candle.volume is not None and candle.volume < 0:
        return True
    return False


def validate_candles(
    candles: list[OHLCV],
    symbol: str,
    interval: Interval,
    source: DataSource,
    expected_count: int | None = None,
) -> DataQualityReport:
    """Valideert een lijst van OHLCV-candles op kwaliteitsproblemen."""
    total = len(candles)
    duplicate_timestamps = 0
    missing_intervals: list[datetime] = []
    out_of_order = 0
    null_values = 0
    invalid_ohlc = 0

    seen_times: set[Any] = set()
    expected_step = _interval_timedelta(interval)
    prev_time: datetime | None = None

    for candle in candles:
        if (
            candle.open is None
            or candle.high is None
            or candle.low is None
            or candle.close is None
            or candle.open_time is None
            or candle.close_time is None
        ):
            null_values += 1

        if _is_invalid_ohlc(candle):
            invalid_ohlc += 1

        key = (candle.symbol, candle.interval, candle.open_time, candle.source)
        if key in seen_times:
            duplicate_timestamps += 1
        seen_times.add(key)

        if prev_time is not None and candle.open_time < prev_time:
            out_of_order += 1
        prev_time = candle.open_time

    sorted_candles = sorted(candles, key=lambda c: c.open_time)
    for i in range(1, len(sorted_candles)):
        gap = sorted_candles[i].open_time - sorted_candles[i - 1].open_time
        if gap > expected_step:
            missing = sorted_candles[i - 1].open_time + expected_step
            while missing < sorted_candles[i].open_time:
                missing_intervals.append(missing)
                missing += expected_step

    penalty = 0.0
    if total > 0:
        penalty += (duplicate_timestamps / total) * 0.3
        penalty += (len(missing_intervals) / max(total, 1)) * 0.25
        penalty += (out_of_order / max(total, 1)) * 0.15
        penalty += (null_values / max(total, 1)) * 0.15
        penalty += (invalid_ohlc / max(total, 1)) * 0.15
        # Extra straf wanneer alle candles volledig ongeldig zijn (alle velden null)
        if null_values == total:
            penalty = 1.0
        # Extra straf wanneer alle candles ongeldige OHLC hebben
        if invalid_ohlc == total:
            penalty = 1.0
    quality_score = max(0.0, min(1.0, 1.0 - penalty))

    return DataQualityReport(
        symbol=symbol,
        interval=interval,
        source=source,
        total_candles=total,
        duplicate_timestamps=duplicate_timestamps,
        missing_intervals=missing_intervals,
        out_of_order_timestamps=out_of_order,
        null_values=null_values,
        invalid_ohlc=invalid_ohlc,
        quality_score=quality_score,
    )


def check_freshness(
    latest_open_time: datetime | None,
    interval: Interval,
    source: DataSource,
    symbol: str,
    max_age_seconds: int,
    incomplete_open: bool = False,
) -> FreshnessCheck:
    """Controleert of de data voor een symbool vers genoeg is.

    age_seconds meet de leeftijd van de candle-open_time, niet de API-responstijd.
    incomplete_open geeft aan of de nieuwste candle nog open is.
    """
    now = datetime.now(timezone.utc)
    age_seconds: float | None = None
    is_fresh = False

    if latest_open_time is not None:
        age_seconds = (now - latest_open_time).total_seconds()
        # Voor een incomplete candle is de "leeftijd" t.o.v. open_time normaal;
        # we beschouwen data nog fresh zolang de candle binnen max_age valt.
        is_fresh = age_seconds <= max_age_seconds

    return FreshnessCheck(
        symbol=symbol,
        interval=interval,
        source=source,
        last_open_time=latest_open_time,
        age_seconds=age_seconds,
        is_fresh=is_fresh,
        max_age_seconds=max_age_seconds,
        incomplete_open=incomplete_open,
    )


__all__ = ["validate_candles", "check_freshness"]