# Changelog

## 2026-11-25 — Fase 1 validatie (kilo/phase-1-validation)
- Volledige fase-1 validatie afgerond tegen alle 16 review-punten:
  1. Gegevensmodellen geïntegreerd in gateway.py (OHLCV met is_closed veld)
  2. CoinGecko gecorrigeerd: USD valuta, volume=0, UTC-tijdstempels, COINGECKO_DAYS mapping
  3. Veilige SQLite-schemamigraties (SCHEMA_VERSION=2, MIGRATIONS, _migrate)
  4. Onvoltooide candles worden bijgewerkt; afgesloten candles niet overschreven
  5. Historische paginering (fetch_historical_paginated) en gap-detectie
  6. Configureerbare scheduler (start_scheduler/stop_scheduler met kill switch)
  7. Ongeldige marktgegevens geweigerd vóór opslag (quality_score == 0.0 check)
  8. Freshness checks gecorrigeerd (alleen afgesloten candles)
  9. Retry-After gerespecteerd, alle API-pogingen geteld
  10. Opslaglimieten inclusief SQLite WAL/SHM bestanden
  11. YAML-configuratie geladen (load_yaml_config, _apply_config)
  12. Kill switch in scheduler en Data Gateway (_check_kill_switch)
  13. Regressietests gecorrigeerd, nieuwe tests toegevoegd (44 unit tests)
  14. Automatische updates getest (update_integrated in integratietests)
  15. Bronvoorwaarden gedocumenteerd met onzekerheden (DATA_LICENSES.md)
  16. CI-configuratie en dependency-lockfile gecontroleerd
- `tests/test_data_gateway.py` — 44 unit tests (offline)
- `tests/test_data_gateway_integration.py` — 10 integratietests (live Binance + CoinGecko)
- `pyproject.toml` — httpx >= 0.27.0, pydantic >= 2.0
- `uv.lock` — 24 packages
- `.github/workflows/ci.yml` — branches bijgewerkt (kilo/phase-1-data, kilo/phase-1-validation, grok/phase-1-review)
- 63/63 tests geslaagd (1 skipped)

## 2026-11-25 — Fase 1 data (kilo/phase-1-data)
- Data Gateway & Store geïmplementeerd in `backend/data_gateway/`:
  - models.py, exceptions.py, rate_limiter.py, store.py, validator.py, cache.py, gateway.py
- `config/data_sources.yaml` — databron configuratie
- `tests/test_data_gateway.py` — 35 unit tests
- `tests/test_data_gateway_integration.py` — 10 integratietests
- `pyproject.toml` — httpx, pydantic dependencies
- `uv.lock` — 24 packages

## 2026-11-25 — Fase 0 validatie (kilo/phase-0-validation)
- uv.lock, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 2026-11-25 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## 2026-11-25 — Voorbereiding
- Onafhankelijk project opgezet. Audit en documentatie voorbereid.
