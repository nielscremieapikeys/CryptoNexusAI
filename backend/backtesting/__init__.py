"""Backtesting module voor CryptoNexusAI — Fase 2.

Deterministische backtest-engine met fictieve transactiekosten,
look-ahead bias preventie en reproduceerbare resultaten.
"""

from __future__ import annotations

from backend.backtesting.models import (
    CostModel,
    BacktestConfig,
    BacktestResult,
    Trade,
    Position,
    PositionStatus,
    OrderSide,
    DatasetSplit,
    BaselineStrategy,
)
from backend.backtesting.engine import BacktestEngine, run_backtest
from backend.backtesting.baselines import (
    BuyAndHoldStrategy,
    SimpleTrendStrategy,
    RandomEntryStrategy,
    MeanReversionStrategy,
    BaseStrategy,
    get_baseline_strategy,
)
from backend.backtesting.dataset import (
    WalkForwardConfig,
    PointInTimeFilter,
    verify_no_lookahead,
    create_walkforward_splits,
    create_single_split,
)
from backend.backtesting.results import (
    save_backtest_result,
    load_backtest_result,
    BacktestResultStore,
    compare_results,
)

__all__ = [
    # Models
    "CostModel",
    "BacktestConfig",
    "BacktestResult",
    "Trade",
    "Position",
    "PositionStatus",
    "OrderSide",
    "DatasetSplit",
    "BaselineStrategy",
    # Engine
    "BacktestEngine",
    "run_backtest",
    # Baselines
    "BaseStrategy",
    "BuyAndHoldStrategy",
    "SimpleTrendStrategy",
    "RandomEntryStrategy",
    "MeanReversionStrategy",
    "get_baseline_strategy",
    # Dataset
    "WalkForwardConfig",
    "PointInTimeFilter",
    "verify_no_lookahead",
    "create_walkforward_splits",
    "create_single_split",
    # Results
    "save_backtest_result",
    "load_backtest_result",
    "BacktestResultStore",
    "compare_results",
]