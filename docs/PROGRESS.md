# Voortgang

## 25 november 2026 — Fase 1 validatie (kilo/phase-1-validation)
- Volledige fase-1 validatie afgerond tegen alle 16 punten uit de review:
  1. ✅ Nieuwe gegevensmodellen geïntegreerd in gateway.py (OHLCV met is_closed veld)
  2. ✅ CoinGecko gecorrigeerd: USD valuta, volume=0 (gratis tier), UTC-tijdstempels, COINGECKO_DAYS interval mapping
  3. ✅ Veilige SQLite-schemamigraties (SCHEMA_VERSION=2, MIGRATIONS dict, _migrate methode)
  4. ✅ Onvoltooide candles worden bijgewerkt; afgesloten candles worden niet overschreven door oudere data
  5. ✅ Historische paginering (fetch_historical_paginated) en gap-detectie geïmplementeerd
  6. ✅ Configureerbare scheduler (start_scheduler/stop_scheduler met kill switch)
  7. ✅ Ongeldige marktgegevens worden geweigerd vóór opslag (quality_score == 0.0 check)
  8. ✅ Freshness checks gecorrigeerd (gebruikt alleen afgesloten candles)
  9. ✅ Retry-After gerespecteerd, alle API-pogingen geteld (attempts counter)
  10. ✅ Opslaglimieten inclusief SQLite WAL/SHM bestanden (_get_total_storage_bytes)
  11. ✅ YAML-configuratie wordt daadwerkelijk geladen (load_yaml_config, _apply_config)
  12. ✅ Kill switch geïntegreerd in scheduler en Data Gateway (_check_kill_switch)
  13. ✅ Alle regressietests gecorrigeerd en nieuwe tests toegevoegd (44 unit tests)
  14. ✅ Automatische updates getest (update_incremental in integratietests)
  15. ✅ Bronvoorwaarden gedocumenteerd met onzekerheden (DATA_LICENSES.md)
  16. ✅ CI-configuratie en dependency-lockfile gecontroleerd

- Data Gateway & Store in `backend/data_gateway/`:
  - models.py — OHLCV, FreshnessCheck, DataQualityReport, StoreStats, RateLimitInfo, exceptions, is_closed veld
  - exceptions.py — GatewayError, SourceUnavailableError, RateLimitExceededError, InvalidDataError, StorageError
  - rate_limiter.py — RateLimiter met weight-based en request-based limieten, Retry-After
  - store.py — SQLite met WAL-mode, schema-migraties (v1→v2), incomplete candle updates, WAL-inclusieve grootte
  - validator.py — validate_candles, check_freshness, kwaliteitsscore met null-detectie
  - cache.py — In-memory cache met TTL
  - gateway.py — DataGateway met kill switch, scheduler, paginering, YAML-config, storage limits
- `config/data_sources.yaml` — databron configuratie (daadwerkelijk geladen door gateway)
- `tests/test_data_gateway.py` — 44 unit tests (offline, geen netwerk)
- `tests/test_data_gateway_integration.py` — 10 integratietests (live Binance + CoinGecko API)
- `pyproject.toml` — httpx >= 0.27.0, pydantic >= 2.0
- `uv.lock` — 24 packages

- Daadwerkelijke verbindingstests uitgevoerd:
  - Binance public API: ✅ BTC/USDT, ETH/USDT, SOL/USDT, DOGE/USDT 1h klines
  - CoinGecko free API: ✅ BTC, ETH, SOL, DOGE OHLC kruiscontrole
  - Rate-limit: Binance x-mbx-used-weight (2 weight per klines call)
  - 63 tests geslaagd, 1 overgeslagen (Python 3.14 waarschuwing)

- Fictief-geld-controle: geen echte orders, geen wallet-toegang, geen verzonnen marktgegevens als fallback

## 25 november 2026 — Fase 0 validatie (kilo/phase-0-validation)
- uv.lock, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 25 november 2026 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## Exacte volgende stap
Wijzigingen committen op branch `kilo/phase-1-validation`. Push naar GitHub verloopt via GitHub Desktop (lokaal commit alleen). Fase 2 (backtests) start pas na expliciete opdracht. Merge niet naar main.
