# Taken

## Projectvoorbereiding
- [x] Audit laten opstellen (Claude).
- [x] Lokale hoofdmap, Obsidian en GitHub Desktop instellen.
- [x] Basisstructuur aanmaken (Kilo).
- [x] Documentatie importeren en controleren.
- [x] Git-branch kilo/phase-0 + push (push geblokkeerd: GitHub-account geschorst).
- [x] Nieuwe branch kilo/phase-0-validation gebaseerd op grok/phase-0-review.
- [x] Nieuwe branch kilo/phase-1-data voor fase 1-ontwikkeling.
- [x] Nieuwe branch kilo/phase-1-validation voor fase 1-validatie.
- [x] Nieuwe branch kilo/phase-1-final voor fase 1-finalisatie.
- [x] Nieuwe branch kilo/phase-2-backtesting voor fase 2-ontwikkeling.
- [ ] Werkafspraken voor Kilo, Grok, ChatGPT en Claude vastleggen en toegang controleren.

## Fase 0 — afgerond
- [x] Open beslissingen behandeld / vastgelegd.
- [x] Hardware en software geïnventariseerd.
- [x] Veilige, uitsluitend gesimuleerde projectbasis en testomgeving.
- [x] Databronvoorwaarden gedocumenteerd (DATA_LICENSES.md).
- [x] Tests, documentatie en acceptatiecriteria.
- [x] Lockfile, CI, kill-switch, Dockerfile, geheimenscan.
- [x] Onafhankelijke review (Grok) + Kilo validatieronde.

## Fase 1 — data (afgerond + gevalideerd + final)
- [x] Data Gateway & Store geïmplementeerd (backend/data_gateway/)
- [x] BTC, ETH, SOL, DOGE ondersteund
- [x] Binance public API + CoinGecko free API geïntegreerd
- [x] Historische OHLCV-gegevens ophaalbaar (met paginering)
- [x] Lokale SQLite-opslag met deduplicatie en schema-migraties
- [x] UTC-tijdstempels
- [x] Bronvermelding en dataversheidscontrole
- [x] Detectie van ontbrekende en dubbele gegevens
- [x] Caching (in-memory met TTL)
- [x] Rate-limitbeheer per bron (met Retry-After)
- [x] Automatische foutafhandeling (retries, rate-limit, source unavailable)
- [x] Opslagbeheer (88 GB SSD, limiet 80 MB, inclusief WAL-bestanden)
- [x] 60 unit tests + 10 integratietests + 12 regressietests (alle geslaagd)
- [x] Geen verzonnen marktgegevens als fallback
- [x] Kill switch geïntegreerd in scheduler en gateway
- [x] Configureerbare scheduler voor periodieke updates
- [x] YAML-configuratie wordt daadwerkelijk geladen

## Fase 2 — backtesting (afgerond)
- [x] Backtesting module geïmplementeerd (backend/backtesting/)
- [x] CostModel met maker/taker fees, slippage, latentie, funding rate
- [x] Dataset splitting: single split + walk-forward met purge/embargo
- [x] Look-ahead bias preventie: PointInTimeFilter, verify_no_lookahead
- [x] Baseline strategieën: buy-and-hold, SMA crossover, random entry, RSI mean reversion
- [x] BacktestEngine: point-in-time signal generation, stop-loss/take-profit, equity curve
- [x] Reproduceerbare runs: data/code/param hashes, deterministische simulatie
- [x] Resultaten opslag: BacktestResultStore, JSON serialisatie, vergelijking
- [x] 31 unit tests in tests/test_backtesting.py (volledig offline)
- [x] Alle tests slagen: 144 passed, 1 skipped
- [x] Fictief-geld-controle: geen echte orders, geen netwerktoegang in tests

## Later (fase 3+): zie MASTERPLAN
- Fase 3: Simulatie & paper trading engine
- Fase 4: Agents & orkestratie
- Fase 5: Dashboard & monitoring
- Fase 6: Memecoin-onderzoek, shadow mode
- Fase 7: Forward paper trading + beslispoort