# Beslissingen

| Onderwerp | Status | Details |
|---|---|---|
| Python-versie | Aandachtspunt | Geïnstalleerd: 3.14.6; masterplan specificeert 3.12+. Freqtrade vereist ≥ 3.11. Compatibiliteit met 3.14 nog onbekend — test vereist vóór fase 2. |
| Databronnen | Beslist | Binance public API (primaire, OHLCV) + CoinGecko free API (kruiscontrole). Beide live getest op 25 nov 2026. Geen API-sleutels vereist. |
| Opslagbackend | Beslist | SQLite (built-in, WAL-mode) in plaats van DuckDB/Parquet (pyarrow/duckdb niet beschikbaar, geen grote packages zonder toestemming). |
| Scheduler | Beslist | In-process asyncio scheduler in DataGateway, kill-switch geïntegreerd, configureerbaar interval (standaard 300s). |
| Configuratie | Beslist | YAML-configuratie (config/data_sources.yaml) wordt geladen via load_yaml_config; pyyaml is runtime dependency (toegevoegd aan pyproject.toml), standaardwaarden gelden bij afwezigheid. |
| UPSERT logica | Beslist | Onvoltooide candles (is_complete=0) worden bijgewerkt; afgesloten candles (is_complete=1) worden NOOIT overschreven. |
| Volume CoinGecko | Beslist | Volume is None (niet 0) voor CoinGecko gratis tier; wordt als kruiscontrole gebruikt, niet als primaire bron. |
| Quote currency | Beslist | Binance: USDT; CoinGecko: USD. Altijd expliciet in OHLCV model. |
| Kill switch | Beslist | Geïntegreerd in scheduler en alle DataGateway methodes via _check_kill_switch(). |
| Storage limits | Beslist | 80 MB standaard, inclusief WAL/SHM bestanden. Afgedwongen via _enforce_storage_limit() in Store.insert_ohlcv(). |

Geen mining of wallets in de onderzoeksapplicatie. Geen echte orders, ook niet als optionele configuratie. Externe platformclaims uit de audit moeten vóór integratie worden geverifieerd.