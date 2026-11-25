# Changelog

## 2026-11-25 — Grok phase-1-review
- Models: `volume` optioneel (None i.p.v. 0), `quote_currency`, `is_complete`.
- Validator: high/low-consistentie en positieve prijzen; `invalid_ohlc` in rapport.
- Store: UPSERT voor onvoltooide candles, nullable volume, afdwingen opslaglimiet.
- Regressietests: `tests/test_phase1_regressions.py`.
- Documentatie: DATA_LICENSES, PROGRESS, KNOWN_ISSUES bijgewerkt met officiële bronnotities.
- Resterend (gateway): CoinGecko interval/granularity, incremental startTime, kill-switch guard, YAML-config laden, scheduler.

## 2026-11-25 — Kilo phase-1-data
- Data Gateway & Store (Binance + CoinGecko), SQLite, rate limiter, validator, tests, CI.

## Eerdere entries
Zie eerdere commits op phase-0 branches.
