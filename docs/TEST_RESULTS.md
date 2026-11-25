# Testresultaten

## 2026-11-25 — Fase 1 data (branch kilo/phase-1-data)

### Unit tests: tests/test_data_gateway.py (35 tests, offline)

| Testgroep | Aantal | Resultaat |
|---|---|---|
| Model tests (OHLCV, asset extractie) | 3 | PASSED |
| Exception tests | 5 | PASSED |
| Rate limiter tests | 4 | PASSED |
| Validator tests (duplicates, missing, out-of-order, null, freshness) | 6 | PASSED |
| Store tests (insert, get, duplicates, time filter, latest, stats, freshness, quality, size, count) | 10 | PASSED |
| Cache tests | 4 | PASSED |
| Gateway error handling tests | 3 | PASSED |
| **Totaal** | **35** | **35 PASSED** |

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

### Samenvatting: 54 passed, 1 skipped

### Gemeten datavertraging (live API calls)
- Binance public API: response time < 2 seconden voor 10 klines (1h interval)
- CoinGecko free API: response time < 2 seconden voor OHLC data
- Rate-limit: Binance x-mbx-used-weight = 2 per klines-call (1200 weight/min limiet)
- CoinGecko: geen rate-limit headers, gratis tier ~10 req/min (conservatief ingesteld)

### Geen verzonnen marktgegevens
Alle tests gebruiken daadwerkelijke API-responsen van Binance en CoinGecko. Geen nepdata als fallback.
