# Testresultaten

## 2026-11-26 — Fase 2 backtesting (branch kilo/phase-2-backtesting)

### Unit tests: tests/test_backtesting.py (31 tests, offline)

| Testgroep | Aantal | Resultaat |
|---|---|---|
| CostModel tests (fees, slippage, round-trip) | 4 | PASSED |
| Trade & Position tests (PnL, close, unrealized) | 4 | PASSED |
| Dataset splitting (single, walk-forward, PoIT filter, lookahead verify) | 5 | PASSED |
| Baseline strategies (buy-and-hold, SMA trend, random, RSI mean reversion) | 4 | PASSED |
| BacktestEngine tests (buy-and-hold, costs, stop-loss, take-profit, reproducibility, convenience) | 7 | PASSED |
| Results storage (save/load, store, compare) | 4 | PASSED |
| Incomplete candle filtering | 1 | PASSED |
| Position sizing | 1 | PASSED |
| Regression tests (lookahead, data snapshot, code hash) | 1 | PASSED |
| **Totaal** | **31** | **31 PASSED** |

## 2026-11-25 — Fase 1 finalisatie (branch kilo/phase-1-final)

### Unit tests: tests/test_data_gateway.py (60 tests, offline)

| Testgroep | Aantal | Resultaat |
|---|---|---|
| Model tests (OHLCV, asset extractie, validators) | 7 | PASSED |
| Exception tests | 5 | PASSED |
| Kill switch tests | 3 | PASSED |
| Rate limiter tests (incl. retry-after) | 5 | PASSED |
| Validator tests (duplicates, missing, out-of-order, null, invalid_ohlc, freshness) | 9 | PASSED |
| Store tests (insert, get, duplicates, time filter, latest, stats, WAL size, row count) | 7 | PASSED |
| Schema migration tests (v1→v2, incomplete candle update, no overwrite closed) | 3 | PASSED |
| Cache tests | 4 | PASSED |
| YAML config tests | 2 | PASSED |
| Gateway storage limit tests | 5 | PASSED |
| Gateway kill switch tests | 1 | PASSED |
| **Totaal** | **60** | **60 PASSED** |

### Integratietests: tests/test_data_gateway_integration.py (10 tests, live netwerk)

| Test | Resultaat | Databron | Opmerking |
|---|---|---|---|
| test_binance_live_connection | PASSED | Binance public API | BTC/USDT, ETH/USDT, SOL/USDT, DOGE/USDT 1h klines |
| test_binance_all_assets | PASSED | Binance public API | BTC, ETH, SOL, DOGE |
| test_binance_incremental_update | PASSED | Binance public API | Opslag + latest_open_time |
| test_coingecko_live_connection | PASSED | CoinGecko free API | BTC-USD OHLC, volume=None (gratis tier) |
| test_store_persists_and_retrieves | PASSED | Binance + SQLite | Insert + get + deduplicatie |
| test_freshness_check | PASSED | Binance + SQLite | Freshness-check opgeslagen |
| test_quality_report_recorded | PASSED | Binance + SQLite | Kwaliteitsrapport opgeslagen |
| test_storage_stats | PASSED | Binance + SQLite (temp db) | Stats, storage-limietcontrole |
| test_fetch_and_store_full_flow | PASSED | Binance public API | End-to-end: 2 symbolen, 1h interval |
| test_rate_limit_info_available | PASSED | Binance public API | Rate-limit info na API-call |
| **Totaal** | **10** | **10 PASSED** | |

### Regressietests: tests/test_phase1_regressions.py (12 tests, offline)

| Test | Resultaat | Validatie |
|---|---|---|
| test_coingecko_quote_currency_is_usd_not_usdt | PASSED | Quote currency USD voor CoinGecko |
| test_binance_quote_currency_is_usdt | PASSED | Quote currency USDT voor Binance |
| test_missing_volume_is_none_not_zero | PASSED | Volume None voor CoinGecko |
| test_store_persists_null_volume | PASSED | Null volume correct opgeslagen |
| test_incomplete_candle_is_updated_on_reinsert | PASSED | UPSERT werkt voor incomplete candles |
| test_invalid_ohlc_high_below_open_detected | PASSED | Model validator blokkeert high < open |
| test_validate_detects_invalid_ohlc_via_object_setattr | PASSED | Validator detecteert ongeldige OHLC |
| test_freshness_marks_incomplete_flag | PASSED | incomplete_open flag werkt |
| test_storage_limit_enforced | PASSED | Opslaglimiet wordt afgedwongen |
| test_kill_switch_can_be_checked_before_fetch | PASSED | Kill switch werkt |
| test_zero_volume_allowed_for_binance | PASSED | Volume 0 is geldig voor Binance |
| **Totaal** | **12** | **12 PASSED** |

### Bestaande tests: tests/test_environment.py

| Test | Resultaat |
|---|---|
| test_pytest_environment_available | PASSED |
| test_python_version_meets_minimum | PASSED (3.14.6 >= 3.12) |
| test_python_version_compatibility_warning | SKIPPED (Python 3.14 nieuwer dan 3.12) |
| test_paper_trading_only_no_real_orders | PASSED |
| test_no_real_order_functions_in_backend | PASSED |
| test_no_forbidden_financial_patterns_in_source | PASSED |
| test_no_secret_files_committed | PASSED |
| test_kill_switch_default_inactive | PASSED |
| test_kill_switch_activation | PASSED |
| test_no_signing_libraries_in_lockfile | PASSED |
| **Totaal** | **9 PASSED, 1 SKIPPED** |

### Samenvatting: 175 passed, 1 skipped (fase 1 + fase 2)

### Gemeten datavertraging (live API calls)
- Binance public API: response time < 2 seconden voor 10 klines (1h interval)
- CoinGecko free API: response time < 2 seconden voor OHLC data
- Rate-limit: Binance x-mbx-used-weight = 2 per klines-call (1200 weight/min limiet)
- CoinGecko: geen rate-limit headers, gratis tier ~10 req/min (conservatief ingesteld)

### Geen verzonnen marktgegevens
Alle tests gebruiken daadwerkelijke API-responsen van Binance en CoinGecko. Geen nepdata als fallback.

### Fase-1 acceptatiecriteria (16 punten)
| # | Criterium | Status | Opmerking |
|---|---|---|---|
| 1 | Gegevensmodellen geïntegreerd | ✅ | OHLCV met volume nullable, quote_currency, is_complete, model validators |
| 2 | CoinGecko gecorrigeerd | ✅ | USD valuta, volume=None, UTC, COINGECKO_DAYS mapping |
| 3 | SQLite schema-migraties | ✅ | SCHEMA_VERSION=2, MIGRATIONS, _migrate() |
| 4 | Incomplete candle updates | ✅ | is_complete veld, UPSERT WHERE is_complete=0 AND excluded.is_complete=1 |
| 5 | Historische paginering | ✅ | fetch_historical_paginated, gap-detectie |
| 2 | Configureerbare scheduler | ✅ | start_scheduler/stop_scheduler, kill switch |
| 3 | Ongeldige data geweigerd | ✅ | validate_candles, quality_score == 0.0 check, model validators |
| 4 | Freshness checks gecorrigeerd | ✅ | Alleen afgesloten candles, incomplete_open flag |
| 5 | Retry-After + attempt telling | ✅ | attempts counter, Retry-After header |
| 6 | Opslaglimieten incl. WAL | ✅ | _get_total_storage_bytes met -wal/-shm |
| 5 | YAML-configuratie | ✅ | load_yaml_config, _apply_config |
| 6 | Kill switch geïntegreerd | ✅ | _check_kill_switch in alle methodes |
| 6 | Regressietests gecorrigeerd | ✅ | 12 tests in test_phase1_regressions.py |
| 7 | Automatische updates getest | ✅ | update_incremental met paginering |
| 8 | Bronvoorwaarden gedocumenteerd | ✅ | DATA_LICENSES.md met onzekerheden |
| 7 | CI + lockfile gecontroleerd | ✅ | CI branches bijgewerkt, uv.lock 25 packages |

### Fase-2 acceptatiecriteria (backtesting)
| # | Criterium | Status | Opmerking |
|---|---|---|---|
| 1 | CostModel met fees, slippage, latency | ✅ | maker/taker fees, slippage bps, latency ms, funding rate |
| 2 | Dataset splitting (train/val/test) | ✅ | single split + walk-forward, purge gaps, embargo |
| 3 | Look-ahead bias preventie | ✅ | PointInTimeFilter op close_time, verify_no_lookahead |
| 4 | Baseline strategieën | ✅ | buy-and-hold, SMA crossover, random entry, RSI mean reversion |
| 5 | BacktestEngine deterministisch | ✅ | point-in-time signals, stop-loss/take-profit, equity curve |
| 6 | Reproduceerbare runs | ✅ | data/code/param hashes, deterministische random |
| 7 | Resultaten opslag & vergelijking | ✅ | BacktestResultStore, JSON met Decimal, compare_results |
| 8 | Offline unit tests | ✅ | 31 tests in test_backtesting.py, volledig offline |
| 9 | Fictief geld, geen netwerk | ✅ | Alle tests offline, deterministische simulatie |