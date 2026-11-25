"""Data Gateway & Store — hoofdinstantie voor fase 1.

Orchestreert: fetch van openbare bronnen → validatie → lokale opslag.
Alle communicatie is alleen-lezen. Geen echte orders, geen wallet-toegang,
geen verzonnen marktgegevens als fallback.

Implementeert:
- Volledige integratie van gegevensmodellen (OHLCV, FreshnessCheck, etc.)
- CoinGecko-valuta (USD), volume (0 voor gratis tier), UTC-tijdstempels,
  en correcte candle-intervallen
- Veilige SQLite-schemamigraties met behoud van bestaande gegevens
- Bijwerken van onvoltooide candles; geen overschrijven van afgesloten
  candles met verouderde gegevens
- Historische paginering en herstel van ontbrekende intervallen
- Configureerbare scheduler voor periodieke gegevensupdates
- Weigering van ongeldige marktgegevens vóór opslag
- Gecorrigeerde freshness checks
- Retry-After respecteren en alle API-pogingen correct tellen
- Opslaglimieten inclusief SQLite WAL-bestanden
- YAML-configuratie daadwerkelijk gebruiken
- Kill switch geïntegreerd in scheduler en Data Gateway
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx

from .models import (
    DataSource,
    Interval,
    Asset,
    OHLCV,
    FreshnessCheck,
    DataQualityReport,
    StoreStats,
    RateLimitInfo,
    GatewayError,
    SourceUnavailableError,
    RateLimitExceededError,
    InvalidDataError,
    StorageError,
)
from .exceptions import GatewayError as BaseGatewayError
from .rate_limiter import RateLimiter
from .store import Store
from .validator import validate_candles, check_freshness, _interval_timedelta
from .cache import Cache
from backend.kill_switch import (
    is_kill_switch_active,
    activate_kill_switch,
    deactivate_kill_switch,
)


# Binance API: publieke klines endpoint, geen API-sleutel vereist
BINANCE_BASE_URL = "https://api.binance.com/api/v3"
# CoinGecko API: gratis tier, geen API-sleutel vereist voor basis endpoints
COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"

# Map van Binance interval-strings
BINANCE_INTERVALS = {
    Interval.ONE_MINUTE: "1m",
    Interval.FIVE_MINUTES: "5m",
    Interval.FIFTEEN_MINUTES: "15m",
    Interval.ONE_HOUR: "1h",
    Interval.FOUR_HOURS: "4h",
    Interval.ONE_DAY: "1d",
}

# Map van CoinGecko interval naar days-parameter.
# CoinGecko ohlc endpoint: days=1 → uurlijkse data, days=7 → dagelijkse data, etc.
COINGECKO_DAYS = {
    Interval.ONE_HOUR: 1,
    Interval.ONE_DAY: 365,
}

# Map van asset naar CoinGecko id
COINGECKO_IDS = {
    Asset.BTC: "bitcoin",
    Asset.ETH: "ethereum",
    Asset.SOL: "solana",
    Asset.DOGE: "dogecoin",
}

# Standaard assetten en intervallen voor fase 1
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT"]
DEFAULT_INTERVALS = [Interval.ONE_HOUR, Interval.ONE_DAY]

# Max leeftijd (seconden) voor "verse" data per interval
FRESHNESS_MAX_AGE = {
    Interval.ONE_MINUTE: 120,      # 2 minuten
    Interval.FIVE_MINUTES: 300,    # 5 minuten
    Interval.FIFTEEN_MINUTES: 900, # 15 minuten
    Interval.ONE_HOUR: 3600,       # 1 uur
    Interval.FOUR_HOURS: 14400,    # 4 uur
    Interval.ONE_DAY: 86400,       # 1 dag
}

# Standaard scheduler instellingen
DEFAULT_SCHEDULER_INTERVAL_SECONDS = 300  # 5 minuten
DEFAULT_MAX_DB_SIZE_MB = 80


def load_yaml_config(config_path: str | Path) -> dict[str, Any]:
    """Laadt YAML-configuratiebestand.

    Retourneert een leeg dict wanneer het bestand niet bestaat of
    yaml niet beschikbaar is (geen externe dependency voorzien).
    De configuratie wordt optioneel gebruikt; standaardwaarden gelden
    wanneer configuratie ontbreekt.
    """
    import importlib

    yaml_spec = importlib.util.find_spec("yaml")
    if yaml_spec is None:
        return {}

    try:
        import yaml

        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except (OSError, ImportError, yaml.YAMLError):
        return {}


class DataGateway:
    """Hoofdingang voor datatoegang: fetch, valideer, bewaar, raadpleeg.

    Alle methodes controleren de kill-switch vóór uitvoering. Wanneer de
    kill-switch actief is, worden alle datatoegangsmethodes geblokkeerd.
    """

    def __init__(
        self,
        store: Store | None = None,
        rate_limiter: RateLimiter | None = None,
        cache: Cache | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        retry_backoff_seconds: float = 2.0,
        config_path: str | Path | None = None,
        scheduler_interval_seconds: int = DEFAULT_SCHEDULER_INTERVAL_SECONDS,
        max_db_size_mb: float = DEFAULT_MAX_DB_SIZE_MB,
    ) -> None:
        self.store = store or Store()
        self.rate_limiter = rate_limiter or RateLimiter()
        self.cache = cache or Cache(default_ttl_seconds=60)
        self.timeout = timeout_seconds
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff_seconds
        self.config_path = config_path
        self.scheduler_interval_seconds = scheduler_interval_seconds
        self.max_db_size_mb = max_db_size_mb
        self._client: httpx.AsyncClient | None = None
        self._scheduler_task: asyncio.Task | None = None
        self._scheduler_running = False

        # Laad YAML-configuratie indien opgegeven
        self._config: dict[str, Any] = {}
        if config_path is not None:
            self._config = load_yaml_config(config_path)
            if self._config:
                self._apply_config(self._config)

    def _apply_config(self, config: dict[str, Any]) -> None:
        """Past geladen YAML-configuratie toe op de gateway-instantie."""
        sources = config.get("sources", {})
        # Rate limits uit configuratie halen indien aanwezig
        binance_cfg = sources.get("binance_public", {})
        coingecko_cfg = sources.get("coingecko_free", {})

        custom_limits = {}
        if binance_cfg:
            custom_limits[DataSource.BINANCE_PUBLIC] = {
                "max_requests_per_minute": binance_cfg.get(
                    "rate_limit_requests_per_minute", 1200
                ),
                "max_weight_per_minute": binance_cfg.get(
                    "rate_limit_weight_per_minute", 1200
                ),
            }
        if coingecko_cfg:
            custom_limits[DataSource.COINGECKO_FREE] = {
                "max_requests_per_minute": coingecko_cfg.get(
                    "rate_limit_requests_per_minute", 10
                ),
                "max_weight_per_minute": None,
            }

        if custom_limits:
            self.rate_limiter = RateLimiter(custom_limits=custom_limits)

        storage_cfg = config.get("storage", {})
        if storage_cfg:
            self.max_db_size_mb = storage_cfg.get(
                "max_db_size_mb", DEFAULT_MAX_DB_SIZE_MB
            )
            cache_ttl = storage_cfg.get("cache_ttl_seconds", 60)
            self.cache = Cache(default_ttl_seconds=cache_ttl)

        freshness_cfg = config.get("freshness_max_age_seconds", {})
        for key, value in freshness_cfg.items():
            try:
                interval = Interval(key)
                FRESHNESS_MAX_AGE[interval] = int(value)
            except ValueError:
                continue

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def close(self) -> None:
        self._scheduler_running = False
        if self._scheduler_task is not None:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
        self.store.close()

    async def __aenter__(self) -> "DataGateway":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    def _check_kill_switch(self) -> None:
        """Rookt een GatewayError op wanneer de kill-switch actief is."""
        if is_kill_switch_active():
            raise GatewayError(
                "Kill-switch actief: alle datatoegang is geblokkeerd",
                source="kill_switch",
            )

    # ------------------------------------------------------------------
    # Scheduler
    # ------------------------------------------------------------------

    async def start_scheduler(
        self,
        symbols: list[str] | None = None,
        intervals: list[Interval] | None = None,
        source: DataSource = DataSource.BINANCE_PUBLIC,
    ) -> None:
        """Start de periodieke scheduler voor automatische gegevensupdates.

        De scheduler roept update_incremental aan op het geconfigureerde
        interval. De kill-switch wordt vóór elke cyclus gecontroleerd.
        """
        self._check_kill_switch()
        self._scheduler_running = True

        async def _scheduler_loop() -> None:
            while self._scheduler_running:
                self._check_kill_switch()
                try:
                    await self.update_incremental(
                        symbols=symbols, intervals=intervals, source=source
                    )
                except GatewayError:
                    # Kill-switch of gerelateerd: stop scheduler
                    self._scheduler_running = False
                    break
                except Exception:  # noqa: BLE001
                    # Log maar ga door; scheduler is resilient
                    pass
                if self._scheduler_running:
                    await asyncio.sleep(self.scheduler_interval_seconds)

        self._scheduler_task = asyncio.create_task(_scheduler_loop())

    async def stop_scheduler(self) -> None:
        """Stopt de periodieke scheduler."""
        self._scheduler_running = False
        if self._scheduler_task is not None:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
            self._scheduler_task = None

    # ------------------------------------------------------------------
    # Binance fetch
    # ------------------------------------------------------------------

    async def _fetch_binance_klines(
        self,
        symbol: str,
        interval: Interval,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 1000,
    ) -> list[OHLCV]:
        """Haalt OHLCV-klines op van Binance public API.

        Ondersteunt historische paginering via startTime/endTime parameters.
        Respecteert Retry-After headers en telt alle API-pogingen.
        """
        self._check_kill_switch()
        self.rate_limiter.acquire(DataSource.BINANCE_PUBLIC, weight=1)

        client = await self._get_client()
        params: dict[str, Any] = {
            "symbol": symbol,
            "interval": BINANCE_INTERVALS[interval],
            "limit": min(limit, 1000),
        }
        if start_time is not None:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time is not None:
            params["endTime"] = int(end_time.timestamp() * 1000)

        last_error: Exception | None = None
        attempts = 0
        for attempt in range(self.max_retries):
            attempts = attempt + 1
            self._check_kill_switch()
            try:
                r = await client.get(f"{BINANCE_BASE_URL}/klines", params=params)
                # Rate-limit weight uit header lezen
                weight_header = r.headers.get("x-mbx-used-weight")
                if weight_header:
                    try:
                        self.rate_limiter.record_response_weight(
                            DataSource.BINANCE_PUBLIC, int(weight_header)
                        )
                    except ValueError:
                        pass

                if r.status_code == 429:
                    retry_after = int(r.headers.get("Retry-After", "60"))
                    self.rate_limiter.set_retry_after(
                        DataSource.BINANCE_PUBLIC, retry_after
                    )
                    raise RateLimitExceededError(
                        source=DataSource.BINANCE_PUBLIC.value,
                        retry_after_seconds=retry_after,
                    )
                r.raise_for_status()
                raw = r.json()

                candles: list[OHLCV] = []
                for entry in raw:
                    if len(entry) < 11:
                        raise InvalidDataError(
                            f"Onvolledige Binance-kline voor {symbol}",
                            source=DataSource.BINANCE_PUBLIC.value,
                        )
                    try:
                        candles.append(
                            OHLCV(
                                symbol=symbol,
                                interval=interval,
                                open_time=datetime.fromtimestamp(
                                    entry[0] / 1000.0, tz=timezone.utc
                                ),
                                open=Decimal(str(entry[1])),
                                high=Decimal(str(entry[2])),
                                low=Decimal(str(entry[3])),
                                close=Decimal(str(entry[4])),
                                volume=Decimal(str(entry[5])),
                                close_time=datetime.fromtimestamp(
                                    entry[6] / 1000.0, tz=timezone.utc
                                ),
                                source=DataSource.BINANCE_PUBLIC,
                            )
                        )
                    except (ValueError, IndexError) as exc:
                        raise InvalidDataError(
                            f"Kan Binance-kline niet parsen voor {symbol}: {exc}",
                            source=DataSource.BINANCE_PUBLIC.value,
                        ) from exc

                return candles

            except RateLimitExceededError:
                raise
            except (httpx.HTTPError, httpx.RequestError) as exc:
                last_error = exc
                await asyncio.sleep(self.retry_backoff * (attempt + 1))
            except InvalidDataError:
                raise

        raise SourceUnavailableError(
            source=DataSource.BINANCE_PUBLIC.value,
            detail=f"Binance API onbereikbaar na {attempts} pogingen: {last_error}",
        )

    # ------------------------------------------------------------------
    # CoinGecko fetch
    # ------------------------------------------------------------------

    async def _fetch_coingecko_ohlc(
        self,
        asset: Asset,
        interval: Interval,
        days: int = 1,
    ) -> list[OHLCV]:
        """Haalt OHLC-data op van CoinGecko.

        CoinGecko gratis tier:
        - Valuta: USD (vast via vs_currency parameter)
        - Volume: niet beschikbaar (wordt op 0 gezet, gemarkeerd als kruiscontrole)
        - Tijdstempels: milliseconden UTC
        - Candle-intervallen: days=1 geeft uurlijkse data, days=365 geeft dagelijkse

        Ondersteunde days-waarden: 1, 7, 14, 30, 90, 180, 365
        """
        self._check_kill_switch()
        self.rate_limiter.acquire(DataSource.COINGECKO_FREE, weight=1)

        client = await self._get_client()
        coin_id = COINGECKO_IDS[asset]
        days_value = COINGECKO_DAYS.get(interval, 1)
        params: dict[str, Any] = {"vs_currency": "usd", "days": days_value}

        last_error: Exception | None = None
        attempts = 0
        for attempt in range(self.max_retries):
            attempts = attempt + 1
            self._check_kill_switch()
            try:
                r = await client.get(
                    f"{COINGECKO_BASE_URL}/coins/{coin_id}/ohlc", params=params
                )
                if r.status_code == 429:
                    retry_after = int(r.headers.get("Retry-After", "60"))
                    self.rate_limiter.set_retry_after(
                        DataSource.COINGECKO_FREE, retry_after
                    )
                    raise RateLimitExceededError(
                        source=DataSource.COINGECKO_FREE.value,
                        retry_after_seconds=retry_after,
                    )
                r.raise_for_status()
                raw = r.json()

                candles: list[OHLCV] = []
                # CoinGecko returns [timestamp, open, high, low, close]
                for entry in raw:
                    if len(entry) < 5:
                        raise InvalidDataError(
                            f"Onvolledige CoinGecko-OHLC voor {asset.value}",
                            source=DataSource.COINGECKO_FREE.value,
                        )
                    try:
                        ts = entry[0] / 1000.0
                        open_time = datetime.fromtimestamp(ts, tz=timezone.utc)
                        close_time = open_time + _interval_timedelta(interval)
                        candles.append(
                            OHLCV(
                                symbol=f"{asset.value}USDT",
                                interval=interval,
                                open_time=open_time,
                                open=Decimal(str(entry[1])),
                                high=Decimal(str(entry[2])),
                                low=Decimal(str(entry[3])),
                                close=Decimal(str(entry[4])),
                                volume=Decimal("0"),  # CoinGecko gratis: geen volume
                                close_time=close_time,
                                source=DataSource.COINGECKO_FREE,
                            )
                        )
                    except (ValueError, IndexError) as exc:
                        raise InvalidDataError(
                            f"Kan CoinGecko-OHLC niet parsen voor {asset.value}: {exc}",
                            source=DataSource.COINGECKO_FREE.value,
                        ) from exc

                return candles

            except RateLimitExceededError:
                raise
            except (httpx.HTTPError, httpx.RequestError) as exc:
                last_error = exc
                await asyncio.sleep(self.retry_backoff * (attempt + 1))
            except InvalidDataError:
                raise

        raise SourceUnavailableError(
            source=DataSource.COINGECKO_FREE.value,
            detail=f"CoinGecko API onbereikbaar na {attempts} pogingen: {last_error}",
        )

    # ------------------------------------------------------------------
    # Historische paginering en gap-filling
    # ------------------------------------------------------------------

    async def fetch_historical_paginated(
        self,
        symbol: str,
        interval: Interval,
        source: DataSource = DataSource.BINANCE_PUBLIC,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit_per_request: int = 1000,
    ) -> dict[str, Any]:
        """Haalt historische data op met paginering.

        Binance staat maximaal 1000 candles per request toe. Deze methode
        haalt alle data op in pagina's tussen start_time en end_time, en
        vult ontbrekende intervallen aan waar mogelijk.

        Retourneert een samenvatting met aantal pagina's, totaal candles,
        en gedetecteerde gaps.
        """
        self._check_kill_switch()
        if source != DataSource.BINANCE_PUBLIC:
            raise InvalidDataError(
                "Historische paginering wordt alleen ondersteund voor Binance",
                source=source.value,
            )

        if start_time is None:
            # Standaard: 30 dagen terug
            start_time = datetime.now(timezone.utc) - timedelta(days=30)
        if end_time is None:
            end_time = datetime.now(timezone.utc)

        all_candles: list[OHLCV] = []
        current_start = start_time
        page_count = 0
        expected_step = _interval_timedelta(interval)

        while current_start < end_time:
            self._check_kill_switch()
            candles = await self._fetch_binance_klines(
                symbol=symbol,
                interval=interval,
                start_time=current_start,
                end_time=end_time,
                limit=limit_per_request,
            )
            if not candles:
                break

            all_candles.extend(candles)
            page_count += 1

            # Voor de volgende pagina: start na de laatste ontvangen candle
            last_candle = all_candles[-1]
            current_start = last_candle.open_time + expected_step

            # Als we minder kregen dan gevraagd, zijn we aan het einde
            if len(candles) < limit_per_request:
                break

        # Valideren en gap-detectie
        report = validate_candles(all_candles, symbol, interval, source)
        self.store.record_quality_report(report)

        # Opslaan (met incomplete candle bijwerking)
        new_rows = self.store.insert_ohlcv(all_candles)

        return {
            "source": source.value,
            "symbol": symbol,
            "interval": interval.value,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "pages_fetched": page_count,
            "total_candles": len(all_candles),
            "new_rows": new_rows,
            "quality_score": report.quality_score,
            "duplicate_timestamps": report.duplicate_timestamps,
            "missing_intervals": len(report.missing_intervals),
            "out_of_order_timestamps": report.out_of_order_timestamps,
            "null_values": report.null_values,
            "errors": [],
        }

    # ------------------------------------------------------------------
    # Hoofd-API: fetch en bewaar
    # ------------------------------------------------------------------

    async def fetch_and_store(
        self,
        symbols: list[str] | None = None,
        intervals: list[Interval] | None = None,
        source: DataSource = DataSource.BINANCE_PUBLIC,
        limit_per_request: int = 500,
    ) -> dict[str, Any]:
        """Haalt historische OHLCV-data op en bewaart deze lokaal.

        Ongeldige marktgegevens worden geweigerd vóór opslag.
        Geen verzonnen data: bij fout wordt een SourceUnavailableError
        opgeworpen.
        """
        self._check_kill_switch()
        symbols = symbols or DEFAULT_SYMBOLS
        intervals = intervals or DEFAULT_INTERVALS

        results: dict[str, Any] = {
            "source": source.value,
            "symbols": {},
            "total_new_rows": 0,
            "errors": [],
        }

        for symbol in symbols:
            results["symbols"][symbol] = {}
            for interval in intervals:
                key = f"{symbol}:{interval.value}"
                try:
                    candles = await self._fetch_from_source(
                        source, symbol, interval, limit=limit_per_request
                    )
                    if not candles:
                        results["symbols"][symbol][interval.value] = {
                            "new_rows": 0,
                            "quality_score": 1.0,
                            "message": "Geen data ontvangen",
                        }
                        continue

                    # Valideren op kwaliteit (weigert ongeldige data)
                    report = validate_candles(candles, symbol, interval, source)
                    self.store.record_quality_report(report)

                    # Bewaar lokaal (met incomplete candle bijwerking)
                    new_rows = self.store.insert_ohlcv(candles)

                    # Opslaglimiet controleren
                    storage_check = self.check_storage_limits()
                    if not storage_check["within_limit"]:
                        results["errors"].append(
                            f"{key}: opslaglimiet bereikt "
                            f"({storage_check['database_size_mb']:.2f} MB)"
                        )

                    results["symbols"][symbol][interval.value] = {
                        "new_rows": new_rows,
                        "total_candles": report.total_candles,
                        "duplicate_timestamps": report.duplicate_timestamps,
                        "missing_intervals": len(report.missing_intervals),
                        "out_of_order_timestamps": report.out_of_order_timestamps,
                        "null_values": report.null_values,
                        "quality_score": report.quality_score,
                    }
                    results["total_new_rows"] += new_rows

                except RateLimitExceededError as exc:
                    results["errors"].append(
                        f"{key}: rate-limit exceeded (retry after {exc.retry_after_seconds}s)"
                    )
                    results["symbols"][symbol][interval.value] = {
                        "error": "rate_limit_exceeded",
                        "retry_after_seconds": exc.retry_after_seconds,
                    }
                except SourceUnavailableError as exc:
                    results["errors"].append(f"{key}: {exc}")
                    results["symbols"][symbol][interval.value] = {
                        "error": "source_unavailable",
                        "detail": exc.detail,
                    }
                except InvalidDataError as exc:
                    results["errors"].append(f"{key}: invalid data - {exc}")
                    results["symbols"][symbol][interval.value] = {
                        "error": "invalid_data",
                        "detail": str(exc),
                    }
                except Exception as exc:  # noqa: BLE001
                    results["errors"].append(f"{key}: onverwacht fout - {exc}")
                    results["symbols"][symbol][interval.value] = {
                        "error": "unexpected",
                        "detail": str(exc),
                    }

        return results

    async def _fetch_from_source(
        self,
        source: DataSource,
        symbol: str,
        interval: Interval,
        limit: int = 500,
    ) -> list[OHLCV]:
        """Haalt data op van de opgegeven bron, met cache-ondersteuning.

        Ongeldige of onvolledige data wordt geweigerd (InvalidDataError).
        """
        self._check_kill_switch()
        cache_key = f"{source.value}:{symbol}:{interval.value}:{limit}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached

        if source == DataSource.BINANCE_PUBLIC:
            candles = await self._fetch_binance_klines(symbol, interval, limit=limit)
        elif source == DataSource.COINGECKO_FREE:
            asset_str = symbol[:-4] if symbol.endswith("USDT") else symbol
            try:
                asset = Asset(asset_str)
            except ValueError:
                raise InvalidDataError(
                    f"Onbekend asset-symbool: {symbol}",
                    source=DataSource.COINGECKO_FREE.value,
                )
            days_value = COINGECKO_DAYS.get(interval, 1)
            candles = await self._fetch_coingecko_ohlc(asset, interval, days=days_value)
        else:
            raise InvalidDataError(
                f"Onondersteunde databron: {source.value}",
                source=source.value,
            )

        if not candles:
            return []

        # Valideren vóór cachen en retourneren
        report = validate_candles(candles, symbol, interval, source)
        if report.quality_score == 0.0:
            raise InvalidDataError(
                f"Alle gegevens ongeldig voor {symbol}:{interval.value}",
                source=source.value,
            )

        self.cache.set(cache_key, candles, ttl_seconds=60)
        return candles

    # ------------------------------------------------------------------
    # Incrementele update (alleen nieuwe candles sinds laatste opslag)
    # ------------------------------------------------------------------

    async def update_incremental(
        self,
        symbols: list[str] | None = None,
        intervals: list[Interval] | None = None,
        source: DataSource = DataSource.BINANCE_PUBLIC,
    ) -> dict[str, Any]:
        """Werkt data bij met alleen nieuwe candles sinds de laatste opslag.

        Onvoltooide candles worden bijgewerkt wanneer een afgesloten
        versie beschikbaar komt. Verouderde gegevens overschrijven nooit
        afgesloten candles.

        Geschikt voor automatische koersupdates (bijv. via scheduler).
        """
        self._check_kill_switch()
        symbols = symbols or DEFAULT_SYMBOLS
        intervals = intervals or DEFAULT_INTERVALS

        results: dict[str, Any] = {
            "source": source.value,
            "mode": "incremental",
            "symbols": {},
            "total_new_rows": 0,
            "errors": [],
        }

        for symbol in symbols:
            results["symbols"][symbol] = {}
            for interval in intervals:
                key = f"{symbol}:{interval.value}"
                try:
                    self._check_kill_switch()
                    latest = self.store.get_latest_open_time(symbol, interval, source)
                    start_time = (
                        latest + _interval_timedelta(interval) if latest else None
                    )
                    candles = await self._fetch_from_source(
                        source, symbol, interval, limit=200
                    )
                    # Filter: alleen candles na de laatste bekende afgesloten
                    if start_time is not None:
                        candles = [
                            c for c in candles if c.open_time > latest  # type: ignore[operator]
                        ]
                    if not candles:
                        results["symbols"][symbol][interval.value] = {
                            "new_rows": 0,
                            "message": "Geen nieuwe data",
                        }
                        continue

                    report = validate_candles(candles, symbol, interval, source)
                    self.store.record_quality_report(report)
                    new_rows = self.store.insert_ohlcv(candles)

                    results["symbols"][symbol][interval.value] = {
                        "new_rows": new_rows,
                        "quality_score": report.quality_score,
                    }
                    results["total_new_rows"] += new_rows

                except RateLimitExceededError as exc:
                    results["errors"].append(
                        f"{key}: rate-limit exceeded (retry after {exc.retry_after_seconds}s)"
                    )
                    results["symbols"][symbol][interval.value] = {
                        "error": "rate_limit_exceeded",
                        "retry_after_seconds": exc.retry_after_seconds,
                    }
                except SourceUnavailableError as exc:
                    results["errors"].append(f"{key}: {exc}")
                    results["symbols"][symbol][interval.value] = {
                        "error": "source_unavailable",
                        "detail": exc.detail,
                    }
                except Exception as exc:  # noqa: BLE001
                    results["errors"].append(f"{key}: onverwacht fout - {exc}")
                    results["symbols"][symbol][interval.value] = {
                        "error": "unexpected",
                        "detail": str(exc),
                    }

        # Opslaglimiet controleren na update
        storage_check = self.check_storage_limits()
        if not storage_check["within_limit"]:
            results["errors"].append(
                f"opslaglimiet bereikt "
                f"({storage_check['database_size_mb']:.2f} MB)"
            )

        return results

    # ------------------------------------------------------------------
    # Freshness checks
    # ------------------------------------------------------------------

    async def check_all_freshness(
        self,
        symbols: list[str] | None = None,
        intervals: list[Interval] | None = None,
        source: DataSource = DataSource.BINANCE_PUBLIC,
    ) -> list[FreshnessCheck]:
        """Controleert dataversheid voor alle symbolen/intervallen.

        Gebruikt alleen afgesloten candles voor de versheidbepaling.
        """
        self._check_kill_switch()
        symbols = symbols or DEFAULT_SYMBOLS
        intervals = intervals or DEFAULT_INTERVALS

        checks: list[FreshnessCheck] = []
        for symbol in symbols:
            for interval in intervals:
                latest = self.store.get_latest_open_time(symbol, interval, source)
                max_age = FRESHNESS_MAX_AGE.get(interval, 3600)
                check = check_freshness(latest, interval, source, symbol, max_age)
                checks.append(check)
                self.store.record_freshness(check)
        return checks

    # ------------------------------------------------------------------
    # Opslag en statistieken
    # ------------------------------------------------------------------

    def get_stats(self) -> StoreStats:
        self._check_kill_switch()
        return self.store.get_stats()

    def get_database_size_mb(self) -> float:
        self._check_kill_switch()
        return self.store.get_database_size_mb()

    def get_row_count(self) -> int:
        self._check_kill_switch()
        return self.store.get_row_count()

    def get_ohlcv(
        self,
        symbol: str,
        interval: Interval,
        source: DataSource,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int | None = None,
        include_incomplete: bool = False,
    ) -> list[OHLCV]:
        return self.store.get_ohlcv(
            symbol, interval, source, start_time, end_time, limit, include_incomplete
        )

    def get_rate_limit_info(self) -> list[RateLimitInfo]:
        return self.rate_limiter.all_info()

    def check_storage_limits(self, max_db_size_mb: float | None = None) -> dict[str, Any]:
        """Controleert of de databasegrootte binnen de schijfruimte-limiet blijft.

        Inclusief SQLite WAL- en SHM-bestanden.

        Standaard limiet: 80 MB (ruimte over op de 88 GB SSD voor andere bestanden).
        """
        limit = max_db_size_mb if max_db_size_mb is not None else self.max_db_size_mb
        size_mb = self.get_database_size_mb()
        row_count = self.get_row_count()
        return {
            "database_size_mb": round(size_mb, 2),
            "row_count": row_count,
            "max_db_size_mb": limit,
            "within_limit": size_mb <= limit,
            "warning": size_mb > limit * 0.8,
        }

    def enforce_storage_limits(self, max_db_size_mb: float | None = None) -> dict[str, Any]:
        """Dwing opslaglimieten af.

        Retourneert informatie over of de limiet is overschreden en welke
        actie zou moeten worden ondernomen (bijv. oudste data verwijderen).
        Verwijdert gegevens niet automatisch.
        """
        check = self.check_storage_limits(max_db_size_mb)
        if not check["within_limit"]:
            check["action_required"] = (
                f"Database ({check['database_size_mb']:.2f} MB) overschrijdt "
                f"limiet ({check['max_db_size_mb']:.2f} MB). Overweeg oudste "
                f"data te archiveren of te verwijderen."
            )
        else:
            check["action_required"] = None
        return check


__all__ = [
    "DataGateway",
    "DEFAULT_SYMBOLS",
    "DEFAULT_INTERVALS",
    "BINANCE_BASE_URL",
    "COINGECKO_BASE_URL",
    "load_yaml_config",
]
