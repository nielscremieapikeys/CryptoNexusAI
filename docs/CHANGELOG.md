# Changelog

## 2026-11-25 — Fase 1 finalisatie (kilo/phase-1-final)
- Alle 16 review-punten geïmplementeerd en gevalideerd:
  1. Gegevensmodellen geïntegreerd (OHLCV met volume nullable, quote_currency, is_complete, model validators)
  2. CoinGecko gecorrigeerd: USD valuta, volume=None, UTC-tijdstempels, COINGECKO_DAYS mapping
  3. Veilige SQLite-schemamigraties (SCHEMA_VERSION=2, MIGRATIONS dict, _migrate met atomiciteit)
  4. Onvoltooide candles worden bijgewerkt; afgesloten candles niet overschreven door oudere data
  5. Historische paginering (fetch_historical_paginated) en gap-detectie
  6. Configureerbare scheduler (start_scheduler/stop_scheduler met kill switch)
  7. Ongeldige marktgegevens geweigerd vóór opslag (validate_candles, quality_score == 0.0 check, model validators)
  8. Freshness checks gecorrigeerd (alleen afgesloten candles, incomplete_open flag)
  9. Retry-After gerespecteerd, alle API-pogingen geteld
  10. Opslaglimieten inclusief SQLite WAL/SHM bestanden
  11. YAML-configuratie geladen (load_yaml_config, _apply_config)
  12. Kill switch in scheduler en Data Gateway (_check_kill_switch)
  13. Regressietests gecorrigeerd, nieuwe tests toegevoegd (12 tests in test_phase1_regressions.py)
  14. Automatische updates getest (update_incremental met paginering)
  15. Bronvoorwaarden gedocumenteerd met onzekerheden (DATA_LICENSES.md)
  16. CI-configuratie en dependency-lockfile gecontroleerd (CI branches bijgewerkt, uv.lock 25 packages)
- PyYAML toegevoegd aan dependencies, uv.lock gegenereerd (25 packages)
- tests/test_phase1_regressions.py toegevoegd (12 regressietests)
- Alle documentatie bijgewerkt
- 90 tests geslaagd (60 unit, 10 integration, 12 regression, 9 environment), 1 skipped

## 2026-11-25 — Fase 1 validatie (kilo/phase-1-validation)
- Alle 16 review-punten geïmplementeerd
- uv.lock, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 2026-11-25 — Fase 1 data (kilo/phase-1-data)
- Data Gateway & Store geïmplementeerd in `backend/data_gateway/`
- config/data_sources.yaml, tests, pyproject.toml, uv.lock

## 2026-11-25 — Fase 0 validatie (kilo/phase-0-validation)
- uv.lock, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 2026-11-25 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## 2026-11-25 — Voorbereiding
- Onafhankelijk project opgezet. Audit en documentatie voorbereid.