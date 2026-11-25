# Testresultaten

## 2026-11-25 — Fase 1 validatie (branch kilo/phase-1-validation)

### Unit tests: tests/test_data_gateway.py (44 tests, offline)

| Testgroep | Aantal | Resultaat |
|---|---|---|
| Model tests (OHLCV, asset extractie) | 3 | PASSED |
| Exception tests | 5 | PASSED |
| Kill switch tests | 3 | PASSED |
| Rate limiter tests (incl. retry-after) | 5 | PASSED |
| Validator tests (duplicates, missing, out-of-order, null, zero-quality, freshness) | 8 | PASSED |
| Store tests (insert, get, duplicates, time filter, latest, stats, WAL size, row count) | 7 | PASSED |
| Schema migration tests (v1→v2, incomplete candle update, no overwrite closed) | 3 | PASSED |
| Cache tests | 4 | PASSED |
| YAML config tests | 2 | PASSED |
| Gateway storage limit tests | 3 | PASSED |
| **Totaal** | **44** | **44 PASSED** |

### Integratietests: tests/test_data_gateway_integration.py (10 tests, live netwerk)

| Test | Resultaat | Databron | Opmerking |
|---|---|---|---|
| test_binance_live_connection | PASSED | Binance public API | BTC/USDT 1h klines, 10 candles |
| test_binance_all_assets | PASSED | Binance public API | BTC, ETH, SOL, DOGE |
| test_binance_incremental_update | PASSED | Binance public API | Opslag + latest_open_time |
| test_coingecko_live_connection | PASSED | CoinGecko free API | BTC OHLC, volume=0 (gratis tier) |
| test_store_persists_and_retrieves | PASSED | Binance + SQLite | Insert + get + deduplicatie |
| test_freshness_check | PASSED | Binance + SQLite | Freshness-check opgeslagen |
| test_quality_report_recorded | PASSED | Binance + SQLite | Kwaliteitsrapport opgeslagen |
| test_storage_stats | PASSED | Binance + SQLite (temp db) | Stats, storage-limietcontrole |
| test_fetch_and_store_full_flow | PASSED | Binance public API | End-to-end: 2 symbolen, 1h interval |
| test_rate_limit_info_available | PASSED | Binance public API | Rate-limit info na API-call |
| **Totaal** | **10** | **10 PASSED** | |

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

### Samenvatting: 63 passed, 1 skipped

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
| 1 | Gegevensmodellen geïntegreerd | ✅ | OHLCV met is_closed, alle modellen gebruikt |
| 2 | CoinGecko gecorrigeerd | ✅ | USD valuta, volume=0, UTC, COINGECKO_DAYS |
| 3 | SQLite schema-migraties | ✅ | SCHEMA_VERSION=2, MIGRATIONS, _migrate |
| 4 | Incomplete candle updates | ✅ | is_checked veld, update logic |
| 5 | Historische paginering | ✅ | fetch_historical_paginated, gap-detectie |
| 6 | Configureerbare scheduler | ✅ | start_scheduler/stop_scheduler |
| 7 | Ongeldige data geweigerd | ✅ | quality_score == 0.0 check vóór opslag |
| 8 | Freshness checks gecorrigeerd | ✅ | Alleen afgesloten candles |
| 9 | Retry-After + attempt telling | ✅ | attempts counter, Retry-After header |
| 10 | Opslaglimieten incl. WAL | ✅ | _get_total_storage_bytes met -wal/-shm |
| 11 | YAML-configuratie | ✅ | load_yaml_config, _apply_config |
| 12 | Kill switch geïntegreerd | ✅ | _check_kill_switch in alle methodes |
| 13 | Regressietests gecorrigeerd | ✅ | 44 unit tests, alle geslaagd |
| 14 | Automatische updates getest | ✅ | update_incremental integratietests |
| 15 | Bronvoorwaarden gedocumenteerd | ✅ | DATA_LICENSES.md met onzekerheden |
| 16 | CI + lockfile gecontroleerd | ✅ | CI branches bijgewerkt, uv.lock 24 packages |
