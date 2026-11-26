# Voortgang

## 26 november 2026 — Fase 2 backtesting (kilo/phase-2-backtesting)
- Backtesting module geïmplementeerd in `backend/backtesting/`:
  - `models.py` — CostModel, BacktestConfig, BacktestResult, Trade, Position, DatasetSplit, BaselineStrategy
  - `engine.py` — BacktestEngine met deterministische simulatie, point-in-time data access, stop-loss/take-profit, equity curve
  - `baselines.py` — BuyAndHoldStrategy, SimpleTrendStrategy (SMA crossover), RandomEntryStrategy (deterministisch), MeanReversionStrategy (RSI)
  - `dataset.py` — Walk-forward splits (train/val/test met purge/embargo), PointInTimeFilter, look-ahead bias verificatie
  - `results.py` — BacktestResultStore, JSON serialisatie met Decimal support, vergelijking van resultaten
- CostModel met maker/taker fees, slippage, latentie, funding rate
- Dataset splitting: single split + walk-forward met configureerbare windows, purge gaps, embargo
- Look-ahead bias preventie: PointInTimeFilter gebruikt close_time, verify_no_lookahead check
- Baselines: buy-and-hold, SMA crossover, deterministische random, RSI mean reversion
- BacktestEngine: point-in-time signal generation, stop-loss/take-profit, equity curve, reproduceerbare runs (data/code/param hashes)
- Resultaten opslag: BacktestResultStore met indexering, zoekopdrachten, vergelijking
- 31 nieuwe unit tests in `tests/test_backtesting.py` (volledig offline)
- Alle bestaande tests blijven slagen: 144 passed, 1 skipped
- Fictief-geld-controle: geen echte orders, geen netwerktoegang in tests, deterministische simulatie

## 25 november 2026 — Fase 1 validatie & finalisatie (kilo/phase-1-final)
- Volledige fase-1 validatie afgerond tegen alle 16 punten uit de review:
  1. ✅ Nieuwe gegevensmodellen geïntegreerd in gateway.py (OHLCV met volume nullable, quote_currency, is_complete, model validators)
  2. ✅ CoinGecko gecorrigeerd: USD valuta, volume=None, UTC-tijdstempels, COINGECKO_DAYS interval mapping
  3. ✅ Veilige SQLite-schemamigraties (SCHEMA_VERSION=2, MIGRATIONS dict, _migrate() met atomiciteit)
  4. ✅ Onvoltooide candles worden bijgewerkt; afgesloten candles worden niet overschreven door oudere data (UPSERT met WHERE is_complete=0 AND excluded.is_complete=1)
  5. ✅ Historische paginering (fetch_historical_paginated) en gap-detectie geïmplementeerd
  6. ✅ Configureerbare scheduler (start_scheduler/stop_scheduler met kill switch, configureerbaar interval)
  7. ✅ Ongeldige marktgegevens worden geweigerd vóór opslag (validate_candles, quality_score == 0.0 check, model validators)
  8. ✅ Freshness checks gecorrigeerd (gebruikt alleen afgesloten candles, incomplete_open flag)
  9. ✅ Retry-After gerespecteerd, alle API-pogingen geteld (attempts counter, Retry-After header)
  10. ✅ Opslaglimieten inclusief SQLite WAL/SHM bestanden (_get_total_storage_bytes telt .db, -wal, -shm)
  11. ✅ YAML-configuratie wordt daadwerkelijk geladen (load_yaml_config, _apply_config)
  12. ✅ Kill switch geïntegreerd in scheduler en Data Gateway (_check_kill_switch in alle methodes)
  13. ✅ Regressietests gecorrigeerd en nieuwe tests toegevoegd (test_phase1_regressions.py, 12 tests)
  14. ✅ Automatische updates getest (update_incremental met paginering bij langere onderbrekingen)
  15. ✅ Bronvoorwaarden gedocumenteerd met onzekerheden (DATA_LICENSES.md met CoinGecko rate limit onzekerheid)
  16. ✅ CI-configuratie en dependency-lockfile gecontroleerd (CI branches bijgewerkt, uv.lock 25 packages incl. PyYAML)

- Data Gateway & Store in `backend/data_gateway/`:
  - models.py — OHLCV met volume nullable, quote_currency, is_complete, model validators voor OHLC validatie
  - exceptions.py — GatewayError, SourceUnavailableError, RateLimitExceededError, InvalidDataError, StorageError
  - rate_limiter.py — RateLimiter met weight-based en request-based limieten, Retry-After
  - store.py — SQLite met WAL-mode, schema-migraties (v1→v2), incomplete candle UPSERT, WAL-inclusieve grootte
  - validator.py — validate_candles met _is_invalid_ohlc, invalid_ohlc tracking, incomplete_open in freshness
  - cache.py — In-memory cache met TTL
  - gateway.py — DataGateway met kill switch, scheduler, paginering, YAML-config, storage limits, CoinGecko USD/volume=None
- `config/data_sources.yaml` — databron configuratie (daadwerkelijk geladen door gateway)
- `tests/test_data_gateway.py` — 60 unit tests (offline, geen netwerk)
- `tests/test_data_gateway_integration.py` — 10 integratietests (live Binance + CoinGecko API)
- `tests/test_phase1_regressions.py` — 12 regressietests voor bevestigde fouten
- `pyproject.toml` — httpx >= 0.27.0, pydantic >= 2.0, pyyaml >= 6.0
- `uv.lock` — 25 packages (incl. PyYAML 6.0.4)

- Daadwerkelijke verbindingstests uitgevoerd:
  - Binance public API: ✅ BTC/USDT, ETH/USDT, SOL/USDT, DOGE/USDT 1h klines
  - CoinGecko free API: ✅ BTC, ETH, SOL, DOGE OHLC (BTC-USD formaat, USD valuta, volume=None)
  - Rate-limit headers: Binance x-mbx-used-weight (2 weight per klines call)
  - 90 tests geslaagd, 1 overgeslagen (Python 3.14 waarschuwing)

- Fictief-geld-controle: geen echte orders, geen wallet-toegang, geen verzonnen marktgegevens als fallback

## 25 november 2026 — Fase 1 validatie (kilo/phase-1-validation)
- Volledige fase-1 validatie afgerond tegen alle 16 punten uit de review
- Data Gateway & Store geïmplementeerd met alle correcties

## 25 november 2026 — Fase 1 data (kilo/phase-1-data)
- Data Gateway & Store geïmplementeerd in `backend/data_gateway/`

## 25 november 2026 — Fase 0 validatie (kilo/phase-0-validation)
- uv.lock, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd

## 25 november 2026 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## Exacte volgende stap
Wijzigingen committen op branch `kilo/phase-2-backtesting`. Push naar GitHub verloopt via GitHub Desktop (lokaal commit alleen). Fase 3 start pas na expliciete opdracht. Merge niet naar main.