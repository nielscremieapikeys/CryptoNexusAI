# Beslissingen

| Onderwerp | Status | Besluit / voorstel |
|---|---|---|
| Project | Bevestigd | CryptoNexusAI, volledig apart van PaperLab |
| Scope | Vastgelegd in projectplan | Onderzoek, backtesting en uitsluitend fictief geld |
| Map | Bevestigd in gesprek | `C:\Projects\CryptoNexusAI` |
| Documentatie | Bevestigd | Obsidian-kluis in `docs/` |
| Versiebeheer | Door gebruiker gemeld | Private GitHub-repository |
| AI-ontwikkeling | Voorgesteld | ChatGPT coördinatie; Kilo lokaal; Grok Build aanvullende taken; Claude audit |
| Architectuur | Voorgesteld uit audit | Vijf LLM-rollen en vier deterministische services |
| Budget | Voorgesteld uitgangspunt | €0, geen uitgaven zonder expliciete toestemming |
| Eerste dataset | Voorgesteld uit audit | BTC/ETH/SOL/DOGE |
| Cloud-LLM | Open | Standaard lokaal tot expliciete keuze; geen gevoelige gegevens versturen |
| Hardware | Deels bekend | RTX 4060 Laptop 8 GB VRAM; RAM en SSD gemeten: 16 GB RAM, 88 GB vrije SSD-ruimte (masterplan adviseert ≥ 200 GB) |
| Python-versie | Aandachtspunt | Geïnstalleerd: 3.14.6; masterplan specificeert 3.12+. Freqtrade vereist ≥ 3.11. Compatibiliteit met 3.14 nog onbekend — test vereist vóór fase 2. |
| Databronnen | Beslist | Binance public API (primaire, OHLCV) + CoinGecko free API (kruiscontrole). Beide live getest op 25 nov 2026. Geen API-sleutels vereist. |
| Opslagbackend | Beslist | SQLite (built-in, WAL-mode) in plaats van DuckDB/Parquet (pyarrow/duckdb niet beschikbaar, geen grote packages zonder toestemming). |
| Scheduler | Beslist | In-process asyncio scheduler in DataGateway, kill-switch geïntegreerd, configureerbaar interval (standaard 300s). |
| Configuratie | Beslist | YAML-configuratie (config/data_sources.yaml) wordt geladen via load_yaml_config; pyyaml is optionele dependency, standaardwaarden gelden bij afwezigheid. |

Geen mining of wallets in de onderzoeksapplicatie. Geen echte orders, ook niet als optionele configuratie. Externe platformclaims uit de audit moeten vóór integratie worden geverifieerd.
