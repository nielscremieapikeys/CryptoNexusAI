"""Dataset splitting en walk-forward validatie voor backtesting.

Voorkomt look-ahead bias door strikte scheiding van train/validation/test sets.
Alle splits zijn reproduceerbaar met vaste seeds.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterator, Optional

from backend.backtesting.models import DatasetSplit


@dataclass(frozen=True, slots=True)
class WalkForwardConfig:
    """Configuratie voor walk-forward splitsing."""
    train_window_days: int = 180      # Train window (bijv. 6 maanden)
    val_window_days: int = 30         # Validation window (bijv. 1 maand)
    test_window_days: int = 30        # Test window (bijv. 1 maand)
    step_days: int = 30               # Hoeveel dagen vooruit per stap
    min_train_days: int = 90          # Minimaal train window
    purge_days: int = 1               # Dagen tussen train en val (gap voor embargo)
    embargo_days: int = 1             # Dagen na test (voorkomt leak naar volgende fold)


def create_walkforward_splits(
    start_date: datetime,
    end_date: datetime,
    config: WalkForwardConfig,
) -> list[DatasetSplit]:
    """Creëer walk-forward splits voor een gegeven daterange.

    Args:
        start_date: Start van beschikbare data (UTC)
        end_date: Einde van beschikbare data (UTC)
        config: WalkForwardConfig met window/step parameters

    Returns:
        Lijst van DatasetSplit objecten, elk met train/val/test vensters.
    """
    if start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=timezone.utc)
    if end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=timezone.utc)

    splits = []
    fold = 0
    current_train_start = start_date

    while True:
        train_end = current_train_start + timedelta(days=config.train_window_days)
        val_start = train_end + timedelta(days=config.purge_days)
        val_end = val_start + timedelta(days=config.val_window_days)
        test_start = val_end + timedelta(days=config.purge_days)
        test_end = test_start + timedelta(days=config.test_window_days)

        # Controleer of we binnen de data range blijven
        if test_end > end_date:
            break

        # Controleer minimaal train window
        if (train_end - current_train_start).days < config.min_train_days:
            break

        split = DatasetSplit(
            name=f"fold_{fold:03d}",
            train_start=current_train_start,
            train_end=train_end,
            val_start=val_start,
            val_end=val_end,
            test_start=test_start,
            test_end=test_end,
        )
        splits.append(split)

        # Stap vooruit
        current_train_start += timedelta(days=config.step_days)
        fold += 1

    return splits


def create_single_split(
    start_date: datetime,
    end_date: datetime,
    train_ratio: float = 0.6,
    val_ratio: float = 0.2,
    test_ratio: float = 0.2,
    purge_days: int = 1,
    embargo_days: int = 1,
) -> DatasetSplit:
    """Creëer een enkele train/val/test split (voor simpele backtests).

    Args:
        start_date: Start van data
        end_date: Einde van data
        train_ratio: Fractie voor training
        val_ratio: Fractie voor validatie
        test_ratio: Fractie voor test
        purge_days: Gap tussen train en val
        embargo_days: Gap na test

    Returns:
        DatasetSplit met de drie vensters.
    """
    if abs(train_ratio + val_ratio + test_ratio - 1.0) > 1e-9:
        raise ValueError("Ratios moeten sommen tot 1.0")

    if start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=timezone.utc)
    if end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=timezone.utc)

    total_days = (end_date - start_date).days
    train_days = int(total_days * train_ratio)
    val_days = int(total_days * val_ratio)
    # Test krijgt de rest
    test_days = total_days - train_days - val_days - 2 * purge_days - embargo_days

    train_start = start_date
    train_end = train_start + timedelta(days=train_days)
    val_start = train_end + timedelta(days=purge_days)
    val_end = val_start + timedelta(days=val_days)
    test_start = val_end + timedelta(days=purge_days)
    test_end = test_start + timedelta(days=test_days)

    return DatasetSplit(
        name="single_split",
        train_start=train_start,
        train_end=train_end,
        val_start=val_start,
        val_end=val_end,
        test_start=test_start,
        test_end=test_end,
    )


@dataclass(frozen=True, slots=True)
class PointInTimeFilter:
    """Filter om alleen data beschikbaar op een bepaald tijdstip te selecteren.

    Voorkomt look-ahead bias door data na cutoff te verwijderen.
    """
    cutoff_time: datetime
    include_cutoff: bool = False

    def __post_init__(self):
        if self.cutoff_time.tzinfo is None:
            object.__setattr__(self, "cutoff_time", self.cutoff_time.replace(tzinfo=timezone.utc))

    def filter_ohlcv(self, candles: list) -> list:
        """Filter OHLCV candles op basis van close_time (niet open_time!)."""
        from backend.data_gateway.models import OHLCV
        filtered = []
        for c in candles:
            if not isinstance(c, OHLCV):
                continue
            # Gebruik close_time want die is het moment waarop de candle gesloten is
            # en de data beschikbaar wordt
            compare_time = c.close_time
            if self.include_cutoff:
                if compare_time <= self.cutoff_time:
                    filtered.append(c)
            else:
                if compare_time < self.cutoff_time:
                    filtered.append(c)
        return filtered

    def filter_features(self, features: list) -> list:
        """Filter feature records op basis van timestamp."""
        filtered = []
        for f in features:
            ts = getattr(f, "timestamp", None) or getattr(f, "ts", None)
            if ts is None:
                continue
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            if self.include_cutoff:
                if ts <= self.cutoff_time:
                    filtered.append(f)
            else:
                if ts < self.cutoff_time:
                    filtered.append(f)
        return filtered


def verify_no_lookahead(
    train_data: list,
    val_data: list,
    test_data: list,
    time_attr: str = "close_time",
) -> bool:
    """Verifieer dat er geen look-ahead bias is tussen splits.

    Args:
        train_data: Trainingsdata
        val_data: Validatiedata
        test_data: Testdata
        time_attr: Attribuutnaam voor tijdstempel (default: close_time)

    Returns:
        True als geen overlap en chronologische volgorde.
    """
    def get_max_time(data):
        if not data:
            return None
        return max(getattr(d, time_attr) for d in data)

    def get_min_time(data):
        if not data:
            return None
        return min(getattr(d, time_attr) for d in data)

    train_max = get_max_time(train_data)
    val_min = get_min_time(val_data)
    val_max = get_max_time(val_data)
    test_min = get_min_time(test_data)

    if train_max and val_min and train_max >= val_min:
        return False
    if val_max and test_min and val_max >= test_min:
        return False

    return True