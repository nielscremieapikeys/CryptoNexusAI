# CryptoNexusAI — Masterplan

Status: werkversie, 25 november 2026. Onafhankelijk project; geen hergebruik van PaperLab. De volledige oorspronkelijke audit is [[CLAUDE_AUDIT]]. Dit bestand bevat de werkbare kern, geen onafhankelijke verificatie van die audit.

## Doel en grenzen
Een lokale, centrale applicatie voor crypto-onderzoek, historische backtests en papertrading met fictief geld. Start met BTC, ETH, SOL en DOGE. Geen echte orders, walletkoppelingen, mining, stortingen, uitbetalingen of brokeraccounts. Gebruik uitsluitend toegestane openbare of read-only data. Geen betaalde diensten zonder uitdrukkelijke toestemming. Cloudmodellen zijn nog niet definitief goedgekeurd; standaard lokaal. Respecteer leeftijdsvoorwaarden en datalicenties.

## Voorgestelde onderdelen
- Data: openbare historische marktdata (o.a. Binance public data, CoinGecko als kruiscontrole); eerst beschikbaarheid, voorwaarden en kwaliteit testen.
- TradingView: menselijke visuele controle, geen scraping of afhankelijkheid van een onbeschikbare publieke API.
- Nansen en CoinStats: optionele read-only onderzoeksbronnen, pas na verificatie; Dune voorlopig alleen documentatie/openbare dashboards waar toegestaan.
- Pump.fun, Kryptex en OKX Wallet: buiten implementatiescope; geen directe koppeling.
- Python met getypeerde modellen; DuckDB/Parquet voor historische data en SQLite voor simulatiestatus zijn voorstellen uit de audit, te toetsen tijdens fase 0.
- Backtesting: eigen simulatielaag of een aantoonbaar uitsluitend offline gebruikte backtestbibliotheek; geen broker-orderfunctionaliteit. Dashboard lokaal en read-only ten opzichte van het ledger.

## Architectuur
Openbare data → Data Gateway & Store → Feature & Signal Service → onderzoeksagents → Risk Engine → Paper Engine → rapport/dashboard. De engine gebruikt uitsluitend virtuele orders en een controleerbaar ledger.

Vijf LLM-rollen: Orchestrator, On-chain & Research Analyst, Market & Sentiment Analyst, Risk Red-Team, Evaluator/Skeptic. Vier deterministische services: Data Gateway & Store, Feature & Signal Service, Risk Engine, Paper Engine + Backtester + Reporter. AI heeft geen toegang tot privésleutels, betaalfuncties of echte orderrechten. Eerst een baseline zonder LLM, dan afzonderlijke rollen evalueren.

## Fases
0. Fundament: inspectie van repo/hardware, veilige configuratie, tests, CI en documentatie.
1. Data: historische datasets, validatie, UTC, bronprovenance en reproduceerbare snapshots.
2. Backtests: gescheiden datasets, kostenmodellen, controle op vooruitkijkbias en baselines.
3. Simulatie: virtueel ledger, risicoregels, crashherstel en tests.
4. Agents: getypeerde uitvoer, bronverificatie, budgetten, evaluatie tegen baseline.
5. Dashboard: datakwaliteit, virtuele portefeuille, analyses, logs en monitoring.
6. Optioneel historisch memecoinonderzoek: eerst dekking en overlevingsbias aantonen; geen echte transacties of handelsplatformautomatisering.
7. Evaluatie: gesimuleerde resultaten vergelijken met baselines; geen overgang naar echt geld.

## Acceptatie
Geen echte transactiecode of credentials; tests voor datavalidatie, ledger-invarianten, ontbrekende/verouderde data, prompt-injectie en reproduceerbaarheid. Leg alle resultaten en beperkingen vast in [[TEST_RESULTS]] en [[KNOWN_ISSUES]]. De gedetailleerde audit blijft een referentie, geen instructie om alle genoemde externe software te installeren.
