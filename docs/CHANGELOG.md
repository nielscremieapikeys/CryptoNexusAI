# Changelog

## 2026-11-25 — Fase 1 data (kilo/phase-1-data)
- Data Gateway & Store geïmplementeerd in `backend/data_gateway/`:
  - `models.py` — getypeerde datamodellen (OHLCV, FreshnessCheck, DataQualityReport, StoreStats, RateLimitInfo, aangepaste exceptions)
  - `exceptions.py` — GatewayError, SourceUnavailableError, RateLimitExceededError, InvalidDataError, StorageError
  - `rate_limiter.py` — rate-limitbeheer per bron (Binance weight-based, CoinGecko request-based)
  - `store.py` — SQLite-gebaseerde lokale opslag (WAL-mode, UNIQUE constraint voor deduplicatie)
  - `validator.py` — datakwaliteitsvalidatie (dubbele, ontbrekende intervallen, out-of-order, null-waarden, kwaliteitsscore)
  - `cache.py` — in-memory cache met TTL
  - `gateway.py` — hoofdingang: fetch → valideer → bewaar, incrementale updates, freshness checks, storage-limietcontrole
- `config/data_sources.yaml` — databron configuratie (Binance public, CoinGecko free)
- `tests/test_data_gateway.py` — 35 unit tests (offline)
- `tests/test_data_gateway_integration.py` — 10 integratietests (live Binance + CoinGecko API)
- `pyproject.toml` — httpx >= 0.27.0, pydantic >= 2.0 als runtime dependencies
- `uv.lock` — opnieuw gegenereerd (24 packages)
- Daadwerkelijke verbindingstests met Binance en CoinGecko: alle geslaagd
- 45/45 tests geslaagd (unit + integration), plus 9 bestaande tests (1 skipped)

## 2026-11-25 — Fase 0 validatie (kilo/phase-0-validation)
- `uv.lock`, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 2026-11-25 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## 2026-11-25 — Voorbereiding
- Onafhankelijk project opgezet. Audit en documentatie voorbereid.
