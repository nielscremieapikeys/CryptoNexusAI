# Voortgang

## 25 november 2026 — Fase 1 data (kilo/phase-1-data)
- Data Gateway & Store geïmplementeerd in `backend/data_gateway/`:
  - `models.py` — getypeerde datamodellen (OHLCV, FreshnessCheck, DataQualityReport, StoreStats, RateLimitInfo, exceptions)
  - `exceptions.py` — aangepaste uitzonderingen (GatewayError, SourceUnavailableError, RateLimitExceededError, InvalidDataError, StorageError)
  - `rate_limiter.py` — rate-limitbeheer per bron (Binance weight-based, CoinGecko request-based)
  - `store.py` — SQLite-gebaseerde lokale opslag (WAL-mode, UNIQUE constraint voor deduplicatie)
  - `validator.py` — datakwaliteitsvalidatie (dubbele, ontbrekende intervallen, out-of-order, null-waarden, kwaliteitsscore)
  - `cache.py` — in-memory cache met TTL
  - `gateway.py` — hoofdingang: fetch → valideer → bewaar, incrementale updates, freshness checks, storage-limietcontrole
- `config/data_sources.yaml` — databron configuratie (Binance, CoinGecko)
- `tests/test_data_gateway.py` — 35 unit tests (offline, geen netwerk)
- `tests/test_data_gateway_integration.py` — 10 integratietests (live Binance + CoinGecko API)
- `pyproject.toml` — httpx en pydantic toegevoegd als runtime dependencies
- `uv.lock` — opnieuw gegenereerd (24 packages)

- Daadwerkelijke verbindingstests uitgevoerd:
  - Binance public API: ✅ BTC/USDT, ETH/USDT, SOL/USDT, DOGE/USDT 1h klines ophaalbaar
  - CoinGecko free API: ✅ BTC, ETH, SOL, DOGE OHLC ophaalbaar
  - Rate-limit headers: Binance x-mbx-used-weight (2 weight per klines call)

- Fictief-geld-controle: geen echte orders, geen wallet-toegang, geen verzonnen marktgegevens als fallback
- Alle tests: 54 passed, 1 skipped (Python 3.14 waarschuwing)

## 25 november 2026 — Fase 0 validatie (kilo/phase-0-validation)
- `uv.lock`, CI-workflow, kill-switch, Dockerfile, geheimenscan, netwerkblokkade toegevoegd
- 7 tests geslaagd, 1 overgeslagen

## 25 november 2026 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md

## Exacte volgende stap
Wijzigingen committen op branch `kilo/phase-1-data`. Push naar GitHub is geblokkeerd (GitHub-account geschorst). Fase 2 (backtests) start pas na expliciete opdracht. Merge niet naar main.
