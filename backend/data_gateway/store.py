"""Lokale gegevensopslag (SQLite) voor historische OHLCV-data en metadata.

Alle tijdstempels worden opgeslagen als UTC. De database gebruikt WAL-mode
voor betere gelijktijdigheid. Geen externe dependencies beyond sqlite3 (built-in).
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

    SCHEMA_VERSION = 1

    def __init__(self, db_path: str | Path = "data/cryptonexusai.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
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
                volume TEXT NOT NULL,
                close_time INTEGER NOT NULL,
                source TEXT NOT NULL,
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
                quality_score REAL NOT NULL,
                checked_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
        # Registreer schema-versie indien nog niet aanwezig
        row = conn.execute(
            "SELECT version FROM schema_meta WHERE version = ?", (self.SCHEMA_VERSION,)
        ).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO schema_meta (version, applied_at) VALUES (?, ?)",
                (
                    self.SCHEMA_VERSION,
                    datetime.now(timezone.utc).isoformat(),
                ),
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

    def insert_ohlcv(self, candles: list[OHLCV]) -> int:
        """Voegt een lijst van OHLCV-candles toe. Dubbele worden genegeerd.

        Retourneert het aantal daadwerkelijk nieuwe rijen.
        """
        conn = self._connect()
        inserted = 0
        try:
            for candle in candles:
                try:
                    cursor = conn.execute(
                        """
                        INSERT OR IGNORE INTO ohlcv
                        (symbol, interval, open_time, open, high, low, close, volume,
                         close_time, source, ingested_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            candle.symbol,
                            candle.interval.value,
                            self._utc_to_epoch_ms(candle.open_time),
                            str(candle.open),
                            str(candle.high),
                            str(candle.low),
                            str(candle.close),
                            str(candle.volume),
                            self._utc_to_epoch_ms(candle.close_time),
                            candle.source.value,
                            candle.ingested_at.isoformat(),
                        ),
                    )
                    if cursor.rowcount > 0:
                        inserted += 1
                except sqlite3.IntegrityError:
                    # Dubbele (UNIQUE constraint) — negeer stilzwijgend
                    continue
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise StorageError(
                f"Fout bij insertie van OHLCV-data: {exc}", operation="insert_ohlcv"
            ) from exc
        return inserted

    def get_ohlcv(
        self,
        symbol: str,
        interval: Interval,
        source: DataSource,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]:
        """Haalt opgeslagen OHLCV-candles op."""
        conn = self._connect()
        query = (
            "SELECT symbol, interval, open_time, open, high, low, close, volume, "
            "close_time, source, ingested_at FROM ohlcv "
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

        return [
            OHLCV(
                symbol=row["symbol"],
                interval=Interval(row["interval"]),
                open_time=self._epoch_ms_to_utc(row["open_time"]),
                open=Decimal(row["open"]),
                high=Decimal(row["high"]),
                low=Decimal(row["low"]),
                close=Decimal(row["close"]),
                volume=Decimal(row["volume"]),
                close_time=self._epoch_ms_to_utc(row["close_time"]),
                source=DataSource(row["source"]),
                ingested_at=datetime.fromisoformat(row["ingested_at"]),
            )
            for row in rows
        ]

    def get_latest_open_time(
        self, symbol: str, interval: Interval, source: DataSource
    ) -> datetime | None:
        """Retourneert het laatste bekende open_time voor een symbool/interval/bron."""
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

    def record_freshness(self, check: FreshnessCheck) -> None:
        """Slaat een dataversheidscontrole op."""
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
        """Slaat een datakwaliteitsrapport op."""
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO quality_reports
                (symbol, interval, source, total_candles, duplicate_timestamps,
                 missing_intervals, out_of_order_timestamps, null_values,
                 quality_score, checked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        """Retourneert opslagstatistieken."""
        conn = self._connect()
        try:
            total_rows = conn.execute(
                "SELECT COUNT(*) FROM ohlcv"
            ).fetchone()[0]
            size_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
            oldest = conn.execute(
                "SELECT MIN(open_time) FROM ohlcv"
            ).fetchone()[0]
            newest = conn.execute(
                "SELECT MAX(open_time) FROM ohlcv"
            ).fetchone()[0]
            symbols = [
                r[0]
                for r in conn.execute("SELECT DISTINCT symbol FROM ohlcv ORDER BY symbol")
            ]
            intervals = [
                r[0]
                for r in conn.execute("SELECT DISTINCT interval FROM ohlcv ORDER BY interval")
            ]
            sources = [
                r[0]
                for r in conn.execute("SELECT DISTINCT source FROM ohlcv ORDER BY source")
            ]
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij ophalen van opslagstatistieken: {exc}", operation="get_stats"
            ) from exc

        return StoreStats(
            total_rows=total_rows,
            database_size_bytes=size_bytes,
            oldest_timestamp=(
                self._epoch_ms_to_utc(oldest) if oldest is not None else None
            ),
            newest_timestamp=(
                self._epoch_ms_to_utc(newest) if newest is not None else None
            ),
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
        """Werkt de bronstatus bij."""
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
        """Retourneert de databasegrootte in megabytes."""
        if not self.db_path.exists():
            return 0.0
        return self.db_path.stat().st_size / (1024 * 1024)

    def get_row_count(self) -> int:
        """Retourneert het totale aantal OHLCV-rijen."""
        conn = self._connect()
        try:
            return conn.execute("SELECT COUNT(*) FROM ohlcv").fetchone()[0]
        except sqlite3.Error as exc:
            raise StorageError(
                f"Fout bij tellen van rijen: {exc}", operation="get_row_count"
            ) from exc
