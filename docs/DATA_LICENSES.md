# Databronnen — licenties en voorwaarden (fase 0)

Dit document legt vast welke openbare bronnen in latere fases mogen worden overwogen en welke voorwaarden nog geverifieerd moeten worden. Niets hier is een goedkeuring om data te downloaden of te herdistribueren.

## Uitgangspunt
- Alleen openbare of expliciet read-only bronnen.
- Geen betaalde diensten zonder expliciete toestemming (DECISIONS).
- Geen scraping van TradingView of andere UI’s.
- Elke bron moet vóór integratie opnieuw worden gecontroleerd op actuele terms of service, rate limits en herdistributieregels.

## Voorgenomen primaire bronnen (nog te verifiëren)

| Bron | Beoogd gebruik | Status verificatie | Opmerkingen |
|------|----------------|--------------------|-------------|
| Binance public data / data.binance.vision | Historische OHLCV (BTC, ETH, SOL, DOGE) | Niet onafhankelijk geverifieerd in fase 0 | Controleer gebruiksvoorwaarden en of bulk-download is toegestaan. |
| CoinGecko (gratis tier) | Kruiscontrole prijzen / marktdata | Niet onafhankelijk geverifieerd | Rate limits en attribution eisen controleren. |
| TradingView | Alleen menselijke visuele controle | Geen API; scraping verboden | Blijft buiten geautomatiseerde pijplijn. |
| Nansen / Dune / CoinStats | Optioneel later, read-only | Audit claims niet herverifieerd | Alleen na expliciete toestemming en creditbudget. |

## Verboden / buiten scope
- Pump.fun als handelsvenue of directe bot-integratie.
- Mining (Kryptex e.d.).
- Wallet- of private-key-koppelingen (OKX Wallet e.d.).
- Elke bron die echte orderplaatsing of transactiesignering mogelijk maakt.

## Actie voor fase 1
1. Download de actuele terms of service van elke beoogde bron.
2. Noteer rate limits, attribution, en of opslag/herdistributie is toegestaan.
3. Leg de beslissing vast in DECISIONS of het beslissingslog.
4. Neem provenance-metadata op in de Data Gateway (bron, ophaaltijd, UTC).

Laatste update: 2026-11-25 (Grok phase-0-review).
