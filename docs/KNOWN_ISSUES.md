# Bekende problemen en open vragen

## Fase 1 — open na Grok review
- **Gateway CoinGecko**: granularity is auto (30m/4h/4d afhankelijk van `days`); code koppelt nog een caller-Interval en zet close_time artificieel. Symbol wordt nog als `*USDT` gelabeld in gateway (model ondersteunt nu `quote_currency`/`BTC-USD`).
- **Incremental updates**: gebruiken geen `startTime` op Binance; bij gaps > limit-candles ontbreekt historie.
- **Scheduler**: geen periodieke update-job.
- **Rate-limiter**: `acquire` wacht niet op `Retry-After`; request wordt vóór response geteld.
- **YAML-config** (`config/data_sources.yaml`) wordt niet geladen door de gateway.
- **Kill-switch**: nog niet gecontroleerd in `fetch_and_store` / `update_incremental`.
- **Freshness**: API-responstijd / data-lag vs candle-leeftijd nog niet volledig gescheiden gemeten.

## Opgelost in grok/phase-1-review (store/models/validator)
- Volume=0 als proxy voor “geen volume” → nu `None`.
- Onvoltooide candles permanent genegeerd → UPSERT.
- Opslaglimiet alleen gerapporteerd → wordt afgedwongen bij insert.
- Zwakke OHLCV-sanity → versterkte validatie.

## Algemeen
- Cloud-LLM keuze open; standaard lokaal.
- Hardware SSD-ruimte aandachtspunt (88 GB).
- Externe claims uit Claude-audit niet allemaal herverifieerd.
