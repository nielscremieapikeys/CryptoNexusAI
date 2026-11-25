# Databronnen — licenties en voorwaarden (fase 1)

Laatste onafhankelijke check: 25 november 2026 (Grok phase-1-review).

## Uitgangspunt
- Alleen openbare / read-only bronnen.
- Geen betaalde diensten zonder expliciete toestemming.
- Geen scraping van UI’s.
- Geen echte orders, wallets of mining.

## Geïntegreerde bronnen

### Binance Public Market Data
- Endpoints zonder auth: o.a. `GET /api/v3/klines` (api.binance.com) en market-data-only hosts (`data-api.binance.vision`).
- Officiële docs: developers.binance.com (Market Data Only URLs, Klines).
- Rate limit: weight-based (~1200 weight/min op publieke endpoints); header `x-mbx-used-weight`.
- Data: OHLCV met volume; tijdstempels ms UTC; paren zoals BTCUSDT (quote = USDT).
- Gebruik: onderzoek / papertrading met fictief geld; herdistributie en commerciële rechten blijven onder Binance terms — opnieuw controleren vóór publicatie van afgeleide datasets.

### CoinGecko Free / Keyless
- Endpoint: `GET /coins/{id}/ohlc` (api.coingecko.com).
- Officiële docs: docs.coingecko.com — granularity is **automatisch** (1–2d → ~30m; 3–30d → 4h; 31d+ → 4d). `interval=hourly|daily` is betaald.
- Geen volume in OHLC-response → in dit project `volume=None`, niet 0.
- Prijzen in `vs_currency` (typisch **usd**), niet USDT.
- Free/keyless: ~10–30 calls/min per IP; Demo-key: 100/min, 10k/maand, attribution, **geen commercial license** op free.
- Data kan tot 2 dagen na dato worden herzien.

## Verboden / buiten scope
Pump.fun trading, mining, wallets, betaalde APIs zonder toestemming, UI-scraping.

## Actiepunten
1. Gateway moet CoinGecko-symbolen als `ASSET-USD` labelen en granularity respecteren.
2. Attribution-string voor CoinGecko vastleggen in UI/rapporten zodra dashboard bestaat.
3. Terms opnieuw checken bij upgrade naar betaalde tiers.
