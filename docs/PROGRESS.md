# Voortgang

## 25 november 2026 — Grok phase-1-review
Branch `grok/phase-1-review` vanuit `kilo/phase-1-data`.

### Bevestigde en deels opgeloste bevindingen (ChatGPT + eigen audit)
| Bevinding | Status |
|---|---|
| USD gelabeld als USDT bij CoinGecko | **Bevestigd + model gefixt** (`quote_currency`, symbol `BTC-USD`) |
| Ontbrekend volume als 0 voorgesteld | **Bevestigd + gefixt** (`volume: Decimal \| None`) |
| Onjuiste CoinGecko-tijdstempels/intervallen | **Bevestigd** — granularity is auto (docs); gateway moet `days`→interval mapping corrigeren (nog open in gateway.py) |
| Onvoltooide candles niet bijgewerkt | **Bevestigd + store UPSERT** |
| Incrementele updates missen geschiedenis bij lange gaps | **Bevestigd** — `update_incremental` gebruikt geen `startTime`; nog open in gateway |
| Ontbrekende scheduler | **Bevestigd** — geen periodieke job; nog open |
| Onvoldoende OHLCV-validatie | **Bevestigd + validator versterkt** |
| Freshness vs candleleeftijd vs API-latency | **Deels** — `incomplete_open` toegevoegd; API-latency nog niet gemeten |
| Rate-limit Retry-After / herhaalde requests | **Bevestigd** — acquire wacht niet; nog open in rate_limiter/gateway |
| Opslaglimiet niet afgedwongen | **Bevestigd + store enforce** |
| YAML-config niet gebruikt | **Bevestigd** — hardcoded in gateway; nog open |
| Kill-switch in data-pad | **Gedeeltelijk** — regressietest aanwezig; gateway roept kill-switch nog niet aan vóór fetch |

### Licenties (officiële bronnen geraadpleegd)
- Binance: publieke market-data endpoints zonder auth (data-api.binance.vision / api.binance.com klines).
- CoinGecko: free/keyless ~10–30 req/min; OHLC zonder volume; auto-granularity; attribution; geen commercial license op free tier. Zie DATA_LICENSES.md update.

### Tests
Nieuwe regressietests in `tests/test_phase1_regressions.py`. Volledige pytest-run in deze agent-omgeving **niet** uitgevoerd (geen uv-sync + netwerkbeperkingen). CI is autoritatief.

### Niet gestart
Fase 2. Geen merge naar main.

## Exacte volgende stap
ChatGPT/reviewer controleert `grok/phase-1-review`. Resterende gateway-fixes (CoinGecko interval mapping, incremental startTime, kill-switch guard, YAML laden, scheduler skeleton) kunnen in een vervolg-commit of door Kilo.
