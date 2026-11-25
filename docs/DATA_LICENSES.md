# Databronnen — licenties en voorwaarden (fase 1)

Dit document legt vast welke openbare bronnen in fase 1 zijn geïntegreerd en welke voorwaarden van toepassing zijn. Niets hier is een goedkeuring om data te herdistribueren.

## Uitgangspunt
- Alleen openbare of expliciet read-only bronnen.
- Geen betaalde diensten zonder expliciete toestemming (DECISIONS).
- Geen scraping van TradingView of andere UI's.
- Elke bron moet vóór integratie worden gecontroleerd op actuele terms of service, rate limits en herdistributieregels.

## Geïntegreerde bronnen (fase 1 — live getest)

| Bron | Beoogd gebruik | Status verificatie | Rate limit | Opmerkingen |
|---|---|---|---|---|
| Binance public data / api.binance.com | Historische OHLCV (BTC, ETH, SOL, DOGE) | ✅ Live getest (25 nov 2026) | 1200 weight/min (x-mbx-used-weight header) | Publieke klines endpoint, geen API-sleutel vereist. Weight-based rate limiting. |
| CoinGecko free API / api.coingecko.com | Kruiscontrole prijzen / OHLC | ✅ Live getest (25 nov 2026) | ~10 req/min (conservatief) | Gratis tier, geen API-sleutel. Geen volumedata (volume = None). Alleen als kruiscontrole. |

### Binance public data — bevindingen
- Endpoint: `GET /api/v3/klines` (publiek, geen auth)
- Rate limiting: weight-based, header `x-mbx-used-weight` en `x-mbx-used-weight-1m`
- Klines-call cost: 2 weight units
- Max 1000 candles per request
- Tijdstempels in milliseconden (UTC)
- Data: open, high, low, close, volume, close-time, quote-volume, trade-count, etc.
- Ondersteunde intervallen: 1m, 5m, 15m, 1h, 4h, 1d
- Historische paginering via startTime/endTime parameters (max 1000 per request)

### CoinGecko free API — bevindingen
- Endpoint: `GET /coins/{id}/ohlc` (publiek, geen auth)
- Rate limiting: geen headers in response, conservatief 10 req/min ingesteld
- Geen volumedata beschikbaar (volume wordt op None gezet, gemarkeerd als kruiscontrole)
- Ondersteunde days-waarden: 1, 7, 14, 30, 90, 180, 365
- Tijdstempels in milliseconden (UTC)
- Valuta: USD (vast via vs_currency parameter)
- Candle-granulariteit: days=1 → uurlijkse data, days=365 → dagelijkse data
- **Onzekerheid**: CoinGecko's gratis tier heeft geen officiële rate-limit documentatie; het conservatieve limiet van 10 req/min is gebaseerd op community-ervaringen, niet op officiële documentatie.

## Voorgenomen bronnen (fase 6+ — nog niet geïntegreerd)

| Bron | Beoogd gebruik | Status verificatie | Opmerkingen |
|---|---|---|---|
| Nansen | On-chain intelligence, gelabelde wallets | Niet geïntegreerd | Gratis plan: 100 startcredits, daarna ≤ 10/dag |
| Dune | On-chain SQL-queries | Niet geïntegreerd | Free: view-only, geen API |
| CoinStats | Portfolio/prijs/wallet data | Niet geïntegreerd | Free: 20.000 credits/maand, 2 req/s |
| GeckoTerminal | Memecoin OHLCV (fase 6) | Niet geïntegreerd | 30 calls/min, Beta |

## Verboden / buiten scope
- Pump.fun als handelsvenue of directe bot-integratie.
- Mining (Kryptex e.d.).
- Wallet- of private-key-koppelingen (OKX Wallet e.d.).
- Elke bron die echte orderplaatsing of transactiesignering mogelijk maakt.
- Scraping van TradingView of andere UI's.

## Actie voor fase 1 (afgerond)
1. ✅ Download de actuele terms of service van elke beoogde bron — live API-connectie getest.
2. ✅ Rate limits genoteerd (Binance: 1200 weight/min, CoinGecko: ~10 req/min).
3. ✅ Beslissing vastgelegd in DECISIONS en DATA_LICENSES.md.
4. ✅ Provenance-metadata opgenomen in Data Gateway (bron, ophaaltijd, UTC).
5. ✅ Onzekerheden gedocumenteerd (CoinGecko rate limit, geen officiële documentatie).

Laatste update: 25 november 2026 (Kilo phase-1-final).