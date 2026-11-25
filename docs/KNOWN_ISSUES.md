# Bekende problemen en open vragen

## Fase 1 finalisatie — resterende punten
- **GitHub push geblokkeerd**: GitHub-account geschorst (403). Alle commits staan alleen lokaal op `kilo/phase-1-final`. Push verloopt via GitHub Desktop (gebruiker moet handmatig pushen).
- **Python 3.14 vs 3.12**: ontwikkelmachine heeft Python 3.14.6; masterplan specificeert 3.12+. `test_python_version_compatibility_warning` is overgeslagen. Freqtrade-compatibiliteit met 3.14 nog onbekend — test vereist vóór fase 2.
- **SSD-ruimte**: 88 GB vrije ruimte; masterplan adviseert ≥ 200 GB voor latere Parquet-data (fase 1+). Database-limiet ingesteld op 80 MB.
- **Docker / WSL2 / Ollama**: niet geïnstalleerd op de gebruikersmachine. Dockerfile bestaat maar kan niet lokaal worden gebouwd.
- **CI nog niet uitgevoerd op GitHub Actions**: workflow is aangepast maar de autoritatieve run gebeurt pas na push (geblokkeerd door account schorsing).
- **CoinGecko gratis tier**: geen volumedata (volume = None), gebruikt alleen als kruiscontrole, niet als primaire bron.
- **Geen DuckDB/Parquet**: pyarrow en duckdb niet geïnstalleerd (geen grote packages zonder toestemming). SQLite gebruikt als opslagbackend in plaats van DuckDB/Parquet zoals in masterplan voorgesteld.
- **Databronverificatie**: Binance en CoinGecko voorwaarden niet onafhankelijk gedownload en gearchiveerd (zie DATA_LICENSES.md).
- **Scheduler niet getest met live API over meerdere cycli**: scheduler start/stop getest in unit tests, maar daadwerkelijke periodieke updates over meerdere cycli alleen getest via update_incremental (enkele cyclus).
- **YAML-configuratie**: `pyyaml` is runtime dependency (toegevoegd aan pyproject.toml). Wanneer pyyaml niet geïnstalleerd is, worden standaardwaarden gebruikt.
- **Kill switch test**: test_gateway_blocks_on_kill_switch werkt maar test is standaard uitgevoerd zonder kill switch actief.

## Overige bekende problemen
- API-beschikbaarheid, actuele prijzen, voorwaarden en licenties uit de Claude-audit zijn **niet** volledig onafhankelijk gecontroleerd (live API-connectie wel getest).
- Cloudmodelkeuze niet bevestigd (standaard lokaal).
- Nog geen implementatie of integratietests voor ledger, backtests of agents.
- Beslissingslog-sjabloon aanwezig; concrete beslissingen blijven in DECISIONS.md.

## Projectgrenzen (ongewijzigd)
- Uitsluitend crypto-onderzoek, backtesting en papertrading met fictief geld.
- Geen echte orders, exchange-accountkoppelingen, walletverbindingen, mining, transactiesignering of betaalfuncties.
- Geen betaalde diensten zonder expliciete toestemming.
- Geen secrets in Git, logs of prompts.