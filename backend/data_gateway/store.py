"""Lokale gegevensopslag (SQLite) voor historische OHLCV-data en metadata.

Alle tijdstempels worden opgeslagen als UTC. WAL-mode voor betere gelijktijdigheid.
Volume mag NULL zijn wanneer de bron geen volume levert.
Onvoltooide candles worden bijgewerkt via UPSERT (niet permanent genegeerd).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from .models import (
    DataSource,
    Interval,
    OHLCV,
    FreshnessCheck,
    DataQualityReport,
    StoreStats,
)
from .exceptions import StorageError


class Store:
    """SQLite-gebaseerde opslag voor OHLCV-data en datakwaliteitsmetadata."""

    SCHEMA_VERSION = 2

    def __init__(
        self,
        db_path: str | Path = "data/cryptonexusai.db",
        max_db_size_mb: float = 80.0,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_db_size_mb = max_db_size_mb
        self._conn: sqlite3.Connection | None = None

    def _connect(self) -> sqlite3.Connection:
        if self._conn is None:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA foreign_keys=ON")
            self._create_tables(conn)
            self._conn = conn
        return self._conn

    def _create_tables(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_meta (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ohlcv (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                interval TEXT NOT NULL,
                open_time INTEGER NOT NULL,
                open TEXT NOT NULL,
                high TEXT NOT NULL,
                low TEXT NOT NULL,
                close TEXT NOT NULL,
                volume TEXT,
                close_time INTEGER NOT NULL,
                source TEXT NOT NULL,
                quote_currency TEXT NOT NULL DEFAULT 'USDT',
                is_complete INTEGER NOT NULL DEFAULT 1,
                ingested_at TEXT NOT NULL,
                UNIQUE(symbol, interval, open_time, source)
            );

            CREATE INDEX IF NOT EXISTS idx_ohlcv_symbol_interval_time
                ON ohlcv(symbol, interval, open_time);
            CREATE INDEX IF NOT EXISTS idx_ohlcv_source
                ON ohlcv(source);

            CREATE TABLE IF NOT EXISTS data_sources (
                source_name TEXT PRIMARY KEY,
                base_url TEXT NOT NULL,
                rate_limit_per_min INTEGER,
                status TEXT NOT NULL DEFAULT 'unknown',
                last_checked TEXT,
                notes TEXT
            );

            CREATE TABLE IF NOT EXISTS freshness_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                interval TEXT NOT NULL,
                source TEXT NOT NULL,
                last_open_time INTEGER,
                age_seconds REAL,
                is_fresh INTEGER NOT NULL,
                max_age_seconds INTEGER NOT NULL,
                checked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS quality_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                interval TEXT NOT NULL,
                source TEXT NOT NULL,
                total_candles INTEGER NOT NULL,
                duplicate_timestamps INTEGER NOT NULL,
                missing_intervals INTEGER NOT NULL,
                out_of_order_timestamps INTEGER NOT NULL,
                null_values INTEGER NOT NULL,
                invalid_ohlc INTEGER NOT NULL DEFAULT 0,
                quality_score REAL NOT NULL,
                checked_at TEXT NOT NULL
            );
            """
        )
        # Migratie: voeg kolommen toe als schema ouder is
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ohlcv)").fetchall()}
        if "quote_currency" not in cols:
            conn.execute("ALTER TABLE ohlcv ADD COLUMN quote_currency TEXT NOT NULL DEFAULT 'USDT'")
        if "is_complete" not in cols:
            conn.execute("ALTER TABLE ohlcv ADD COLUMN is_complete INTEGER NOT NULL DEFAULT 1")
        
        # Migratie: volume kolom moet NULL kunnen zijn voor CoinGecko data
        # SQLite ondersteunt geen ALTER COLUMN DROP NOT NULL, dus hermaak tabel indien nodig
        volume_not_null = False
        for r in conn.execute("PRAGMA table_info(ohlcv)").fetchall():
            if r[1] == "volume" and r[3] == 1:  # notnull == 1 betekent NOT NULL
                volume_not_null = True
                break
        if volume_not_null:
            self._migrate_volume_nullable(conn)
        
        qcols = {r[1] for r in conn.execute("PRAGMA table_info(quality_reports)").fetchall()}
        if "invalid_ohlc" not in qcols:
            conn.execute("ALTER TABLE quality_reports ADD COLUMN invalid_ohlc INTEGER NOT NULL DEFAULT 0")
        conn.commit()

        row = conn.execute(
            "SELECT version FROM schema_meta WHERE version = ?", (self.SCHEMA_VERSION,)
        ).fetchone()
        if row is None:
            conn.execute(
                "INSERT OR REPLACE INTO schema_meta (version, applied_at) VALUES (?, ?)",
                (self.SCHEMA_VERSION, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()

    def _migrate_volume_nullable(self, conn: sqlite3.Connection) -> None:
        """Migreert de ohlcv tabel zodat volume NULL mag zijn.
        
        SQLite ondersteunt geen ALTER COLUMN DROP NOT NULL, dus we maken
        een nieuwe tabel aan met het juiste schema, kopiëren de data,
        en vervangen de oude tabel.
        """
        # Maak nieuwe tabel met volume NULLABLE
        conn.executescript(
            """
            CREATE TABLE ohlcv_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                interval TEXT NOT NULL,
                open_time INTEGER NOT NULL,
                open TEXT NOT NULL,
                high TEXT NOT NULL,
                low TEXT NOT NULL,
                close TEXT NOT NULL,
                volume TEXT,  -- NULLABLE voor CoinGecko
                close_time INTEGER NOT NULL,
                source TEXT NOT NULL,
                quote_currency TEXT NOT NULL DEFAULT 'USDT',
                is_complete INTEGER NOT NULL DEFAULT 1,
                ingested_at TEXT NOT NULL,
                UNIQUE(symbol, interval, open_time, source)
            );
            
            CREATE INDEX IF NOT EXISTS idx_ohlcv_symbol_interval_time_new
                ON ohlcv_new(symbol, interval, open_time);
            CREATE INDEX IF NOT EXISTS idx_ohlcv_source_new
                ON ohlcv_new(source);
            """
        )
        
        # Kopieer data
        conn.execute(
            """
            INSERT INTO ohlcv_new
            (id, symbol, interval, open_time, open, high, low, close, volume,
             close_time, source, quote_currency, is_complete, ingested_at)
            SELECT id, symbol, interval, open_time, open, high, low, close, volume,
                   close_time, source, quote_currency, is_complete, ingested_at
            FROM ohlcv
            """
        )
        
        # Vervang oude tabel
        conn.execute("DROP TABLE ohlcv")
        conn.execute("ALTER TABLE ohlcv_new RENAME TO ohlcv")
        
        # Herstel indexes (worden niet meegenomen bij RENAME)
        conn.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_ohlcv_symbol_interval_time
                ON ohlcv(symbol, interval, open_time);
            CREATE INDEX IF NOT EXISTS idx_ohlcv_source
                ON ohlcv(source);
            """
        )
        conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _utc_to_epoch_ms(self, dt: datetime) -> int:
        return int(dt.timestamp() * 1000)

    def _epoch_ms_to_utc(self, ms: int) -> datetime:
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)

    def _enforce_storage_limit(self) -> None:
        """Blokkeert inserts wanneer de database de limiet overschrijdt.
        
        Gebruikt get_database_size_mb() wat WAL en SHM bestanden meerekent.
        """
        size_mb = self.get_database_size_mb()
        if size_mb > self.max_db_size_mb:
            raise StorageError(
                f"Opslaglimiet overschreden: {size_mb:.2f} MB > {self.max_db_size_mb} MB",
                operation="enforce_storage_limit",
            )

    def insert_ohlcv(self, candles: list[OHLCV]) -> int:
        """Voegt OHLCV-candles toe of werkt onvoltooide candles bij (UPSERT).

        Retourneert het aantal nieuwe of bijgewerkte rijen.
        
        UPSERT logica:
        - Nieuwe candles worden altijd ingevoegd
        - Onvoltooide candles (is_complete=0) worden bijgewerkt wanneer een complete versie binnenkomt
        - Voltooide candles (is_complete=1) worden NOOIT overschreven, zelfs niet door andere complete candles
        """
        self._enforce_storage_limit()
        conn = self._connect()
        affected = 0
        try:
            for candle in candles:
                vol = str(candle.volume) if candle.volume is not None else None
                cursor = conn.execute(
                    """
                    INSERT INTO ohlcv
                    (symbol, interval, open_time, open, high, low, close, volume,
                     close_time, source, quote_currency, is_complete, ingested_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(symbol, interval, open_time, source) DO UPDATE SET
                        open = excluded.open,
                        high = excluded.high,
                        low = excluded.low,
                        close = excluded.close,
                        volume = excluded.volume,
                        close_time = excluded.close_time,
                        quote_currency = excluded.quote_currency,
                        is_complete = excluded.is_complete,
                        ingested_at = excluded.ingested_at
                    WHERE ohlcv.is_complete = 0 AND excluded.is_complete = 1
                    """,
                    (
                        candle.symbol,
                        candle.interval.value,
                        self._utc_to_epoch_ms(candle.open_time),
                        str(candle.open),
                        str(candle.high),
                        str(candle.low),
                        str(candle.close),
                        str(candle.volume) if candle.volume is not None else None,
                        self._utc_to_epoch_ms(candle.close_time),
                        candle.source.value,
                        candle.quote_currency,
                        1 if candle.is_complete else 0,
                        candle.ingested_at.isoformat(),
                    ),
                )
                if cursor.rowcount > 0:
                    affected += 1
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise StorageError(
                f"Fout bij insertie van OHLCV-data: {exc}", operation="insert_ohlcv"
            ) from exc
        return affected

    def get_ohlcv(
        self,
        symbol: str,
        interval: Interval,
        source: DataSource,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]:
        conn = self._connect()
        query = (
            "SELECT symbol, interval, open_time, open, high, low, close, volume, "
            "close_time, source, quote_currency, is_complete, ingested_at FROM ohlcv "
            "WHERE symbol = ? AND interval = ? AND source = ?"
        )
        params: list[Any] = [symbol, interval.value, source.value]
        if start_time is not None:
            query += " AND open_time >= ?"
            params.append(self._utc_to_epoch_ms(start_time))
        if end_time is not None:
            query += " AND open_time <= ?"
            params.append(self._utc_to_epoch_ms(end_time))
        query += " ORDER BY open_time ASC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        try:
            rows = conn.execute(query, params).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van OHLCV-data: {exc}", operation="get_ohlcv"
            ) from exc

        result: list[OHLCV] = []
        for row in rows:
            vol_raw = row["volume"]
            result.append(
                OHLCV(
                    symbol=row["symbol"],
                    interval=Interval(row["interval"]),
                    open_time=self._epoch_ms_to_utc(row["open_time"]),
                    open=Decimal(row["open"]),
                    high=Decimal(row["high"]),
                    low=Decimal(row["low"]),
                    close=Decimal(row["close"]),
                    volume=Decimal(vol_raw) if vol_raw is not None else None,
                    close_time=self._epoch_ms_to_utc(row["close_time"]),
                    source=DataSource(row["source"]),
                    quote_currency=row["quote_currency"] or "USDT",
                    is_complete=bool(row["is_complete"]),
                    ingested_at=datetime.fromisoformat(row["ingested_at"]),
                )
            )
        return result

    def get_latest_open_time(
        self, symbol: str, interval: Interval, source: DataSource
    ) -> datetime | None:
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT open_time FROM ohlcv
                WHERE symbol = ? AND interval = ? AND source = ?
                ORDER BY open_time DESC LIMIT 1
                """,
                (symbol, interval.value, source.value),
            ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van laatste open_time: {exc}",
                operation="get_latest_open_time",
            ) from exc
        if row is None:
            return None
        return self._epoch_ms_to_utc(row["open_time"])

    def get_latest_complete_open_time(
        self, symbol: str, interval: Interval, source: DataSource
    ) -> datetime | None:
        """Haalt de laatste open_time op van een AFGESLOTEN candle (is_complete=1).
        
        Gebruikt voor freshness checks om niet de lopende (incomplete) candle te meten.
        """
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT open_time FROM ohlcv
                WHERE symbol = ? AND interval = ? AND source = ? AND is_complete = 1
                ORDER BY open_time DESC LIMIT 1
                """,
                (symbol, interval.value, source.value),
            ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van laatste complete open_time: {exc}",
                operation="get_latest_complete_open_time",
            ) from exc
        if row is None:
            return None
        return self._epoch_ms_to_utc(row["open_time"])

    def get_latest_incomplete_open_time(
        self, symbol: str, interval: Interval, source: DataSource
    ) -> datetime | None:
        """Haalt de open_time op van de laatste ONVOLLEDIGE candle (is_complete=0).
        
        Retourneert None als er geen incomplete candle is.
        """
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT open_time FROM ohlcv
                WHERE symbol = ? AND interval = ? AND source = ? AND is_complete = 0
                ORDER BY open_time DESC LIMIT 1
                """,
                (symbol, interval.value, source.value),
            ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van laatste incomplete open_time: {exc}",
                operation="get_latest_incomplete_open_time",
            ) from exc
        if row is None:
            return None
        return self._epoch_ms_to_utc(row["open_time"])

    def record_freshness(self, check: FreshnessCheck) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO freshness_log
                (symbol, interval, source, last_open_time, age_seconds, is_fresh,
                 max_age_seconds, checked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    check.symbol,
                    check.interval.value,
                    check.source.value,
                    (
                        self._utc_to_epoch_ms(check.last_open_time)
                        if check.last_open_time is not None
                        else None
                    ),
                    check.age_seconds,
                    1 if check.is_fresh else 0,
                    check.max_age_seconds,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise StorageError(
                f"Fout bij opslaan van freshness-check: {exc}",
                operation="record_freshness",
            ) from exc

    def record_quality_report(self, report: DataQualityReport) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO quality_reports
                (symbol, interval, source, total_candles, duplicate_timestamps,
                 missing_intervals, out_of_order_timestamps, null_values,
                 invalid_ohlc, quality_score, checked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.symbol,
                    report.interval.value,
                    report.source.value,
                    report.total_candles,
                    report.duplicate_timestamps,
                    len(report.missing_intervals),
                    report.out_of_order_timestamps,
                    report.null_values,
                    report.invalid_ohlc,
                    report.quality_score,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise StorageError(
                f"Fout bij opslaan van kwaliteitsrapport: {exc}",
                operation="record_quality_report",
            ) from exc

    def get_stats(self) -> StoreStats:
        conn = self._connect()
        try:
            total_rows = conn.execute("SELECT COUNT(*) FROM ohlcv").fetchone()[0]
            size_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
            oldest = conn.execute("SELECT MIN(open_time) FROM ohlcv").fetchone()[0]
            newest = conn.execute("SELECT MAX(open_time) FROM ohlcv").fetchone()[0]
            symbols = [r[0] for r in conn.execute("SELECT DISTINCT symbol FROM ohlcv ORDER BY symbol")]
            intervals = [r[0] for r in conn.execute("SELECT DISTINCT interval FROM ohlcv ORDER BY interval")]
            sources = [r[0] for r in conn.execute("SELECT DISTINCT source FROM ohlcv ORDER BY source")]
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van opslagstatistieken: {exc}", operation="get_stats"
            ) from exc

        return StoreStats(
            total_rows=total_rows,
            database_size_bytes=size_bytes,
            oldest_timestamp=self._epoch_ms_to_utc(oldest) if oldest is not None else None,
            newest_timestamp=self._epoch_ms_to_utc(newest) if newest is not None else None,
            symbols=symbols,
            intervals=intervals,
            sources=sources,
        )

    def record_source_status(
        self,
        source: DataSource,
        base_url: str,
        status: str,
        notes: str | None = None,
    ) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO data_sources (source_name, base_url, status, last_checked, notes)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(source_name) DO UPDATE SET
                    base_url = excluded.base_url,
                    status = excluded.status,
                    last_checked = excluded.last_checked,
                    notes = excluded.notes
                """,
                (
                    source.value,
                    base_url,
                    status,
                    datetime.now(timezone.utc).isoformat(),
                    notes,
                ),
            )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise StorageError(
                f"Fout bij bijwerken van bronstatus: {exc}",
                operation="record_source_status",
            ) from exc

    def get_database_size_mb(self) -> float:
        if not self.db_path.exists():
            return 0.0
        total_size = self.db_path.stat().st_size
        # Voeg WAL en SHM bestanden toe als ze bestaan (SQLite WAL mode)
        wal_path = Path(str(self.db_path) + "-wal")
        shm_path = Path(str(self.db_path) + "-shm")
        if wal_path.exists():
            total_size += wal_path.stat().st_size
        if shm_path.exists():
            total_size += shm_path.stat().st_size
        return total_size / (1024 * 1024)

    def get_row_count(self) -> int:
        conn = self._connect()
        try:
            return conn.execute("SELECT COUNT(*) FROM ohlcv").fetchone()[0]
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij tellen van rijen: {exc}", operation="get_row_count"
            ) from exc