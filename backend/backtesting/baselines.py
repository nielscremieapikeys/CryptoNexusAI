"""Baseline strategieën voor backtesting vergelijking.

Alle baselines zijn deterministisch en reproduceerbaar.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from backend.backtesting.models import (
    BacktestConfig,
    BacktestResult,
    BaselineStrategy,
    CostModel,
    OrderSide,
    Position,
    Trade,
)


class BaseStrategy(ABC):
    """Basisklasse voor alle strategieën."""

    @abstractmethod
    def generate_signals(
        self,
        candles: list,
        current_index: int,
        config: BacktestConfig,
    ) -> list[tuple[OrderSide, Optional[Decimal], Optional[Decimal]]]:
        """Genereer handelssignalen voor de huidige candle.

        Returns:
            Lijst van (side, stop_loss_pct, take_profit_pct) tuples.
            Lege lijst = geen signaal.
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """Naam van de strategie."""
        pass


class BuyAndHoldStrategy(BaseStrategy):
    """Buy-and-hold baseline: koop op eerste dag, houd tot het einde."""

    def __init__(self):
        self._entered = False

    def name(self) -> str:
        return "buy_and_hold"

    def generate_signals(
        self,
        candles: list,
        current_index: int,
        config: BacktestConfig,
    ) -> list[tuple[OrderSide, Optional[Decimal], Optional[Decimal]]]:
        if self._entered:
            return []

        # Alleen op de eerste candle kopen
        if current_index == 0:
            self._entered = True
            return [(OrderSide.BUY, config.stop_loss_pct, config.take_profit_pct)]
        return []


class SimpleTrendStrategy(BaseStrategy):
    """Eenvoudige trend-volgend strategie: SMA crossover.

    Koopt wanneer korte SMA > lange SMA (golden cross)
    Verkoopt wanneer korte SMA < lange SMA (death cross)
    """

    def __init__(self, short_window: int = 10, long_window: int = 30):
        self.short_window = short_window
        self.long_window = long_window
        self._position_open = False

    def name(self) -> str:
        return f"sma_cross_{self.short_window}_{self.long_window}"

    def _calculate_sma(self, candles: list, window: int, index: int) -> Optional[Decimal]:
        """Bereken SMA voor gegeven window tot en met index."""
        if index < window - 1:
            return None
        closes = [c.close for c in candles[index - window + 1:index + 1]]
        return sum(closes, Decimal("0")) / Decimal(window)

    def generate_signals(
        self,
        candles: list,
        current_index: int,
        config: BacktestConfig,
    ) -> list[tuple[OrderSide, Optional[Decimal], Optional[Decimal]]]:
        short_sma = self._calculate_sma(candles, self.short_window, current_index)
        long_sma = self._calculate_sma(candles, self.long_window, current_index)

        if short_sma is None or long_sma is None:
            return []

        signals = []

        # Golden cross: short SMA crosses above long SMA
        if current_index > 0:
            prev_short = self._calculate_sma(candles, self.short_window, current_index - 1)
            prev_long = self._calculate_sma(candles, self.long_window, current_index - 1)

            if prev_short is not None and prev_long is not None:
                # Long entry
                if prev_short <= prev_long and short_sma > long_sma and not self._position_open:
                    self._position_open = True
                    signals.append((OrderSide.BUY, config.stop_loss_pct, config.take_profit_pct))

                # Long exit / Short entry
                elif prev_short >= prev_long and short_sma < long_sma and self._position_open:
                    self._position_open = False
                    if config.allow_short:
                        signals.append((OrderSide.SELL, config.stop_loss_pct, config.take_profit_pct))
                    else:
                        # Alleen exit, geen short
                        pass

        return signals


class RandomEntryStrategy(BaseStrategy):
    """Willekeurige instap strategie met vaste seed voor reproduceerbaarheid.

    Gebruikt een deterministische random generator.
    """

    def __init__(self, entry_probability: float = 0.1, seed: int = 42):
        self.entry_probability = entry_probability
        self._rng_state = seed
        self._position_open = False

    def name(self) -> str:
        return f"random_{self.entry_probability:.2f}"

    def _next_random(self) -> float:
        """Simple LCG voor deterministische random numbers."""
        self._rng_state = (1664525 * self._rng_state + 1013904223) & 0xFFFFFFFF
        return self._rng_state / 0xFFFFFFFF

    def generate_signals(
        self,
        candles: list,
        current_index: int,
        config: BacktestConfig,
    ) -> list[tuple[OrderSide, Optional[Decimal], Optional[Decimal]]]:
        if self._position_open:
            # Willekeurig besluiten of we sluiten
            if self._next_random() < 0.05:  # 5% kans om te sluiten per dag
                self._position_open = False
                return [(OrderSide.SELL, None, None)]
            return []

        # Willekeurig besluiten of we openen
        if self._next_random() < self.entry_probability:
            self._position_open = True
            return [(OrderSide.BUY, config.stop_loss_pct, config.take_profit_pct)]

        return []


class MeanReversionStrategy(BaseStrategy):
    """Mean reversion strategie gebaseerd op RSI.

    Koopt wanneer RSI < oversold (bijv. 30)
    Verkoopt wanneer RSI > overbought (bijv. 70)
    """

    def __init__(self, rsi_window: int = 14, oversold: float = 30.0, overbought: float = 70.0):
        self.rsi_window = rsi_window
        self.oversold = oversold
        self.overbought = overbought
        self._position_open = False

    def name(self) -> str:
        return f"rsi_mean_rev_{self.rsi_window}_{int(self.oversold)}_{int(self.overbought)}"

    def _calculate_rsi(self, candles: list, index: int) -> Optional[float]:
        """Bereken RSI voor gegeven index."""
        if index < self.rsi_window:
            return None

        gains = []
        losses = []
        for i in range(index - self.rsi_window + 1, index + 1):
            if i == 0:
                continue
            change = float(candles[i].close - candles[i - 1].close)
            if change > 0:
                gains.append(change)
                losses.append(0.0)
            else:
                gains.append(0.0)
                losses.append(abs(change))

        avg_gain = sum(gains) / len(gains) if gains else 0
        avg_loss = sum(losses) / len(losses) if losses else 0

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def generate_signals(
        self,
        candles: list,
        current_index: int,
        config: BacktestConfig,
    ) -> list[tuple[OrderSide, Optional[Decimal], Optional[Decimal]]]:
        rsi = self._calculate_rsi(candles, current_index)
        if rsi is None:
            return []

        signals = []

        # Oversold -> Long entry
        if rsi < self.oversold and not self._position_open:
            self._position_open = True
            signals.append((OrderSide.BUY, config.stop_loss_pct, config.take_profit_pct))

        # Overbought -> Exit (of Short als toegestaan)
        elif rsi > self.overbought and self._position_open:
            self._position_open = False
            if config.allow_short:
                signals.append((OrderSide.SELL, config.stop_loss_pct, config.take_profit_pct))

        return signals


def get_baseline_strategy(strategy: BaselineStrategy, **kwargs) -> BaseStrategy:
    """Factory functie voor baseline strategieën."""
    if strategy == BaselineStrategy.BUY_AND_HOLD:
        return BuyAndHoldStrategy()
    elif strategy == BaselineStrategy.SIMPLE_TREND:
        return SimpleTrendStrategy(
            short_window=kwargs.get("short_window", 10),
            long_window=kwargs.get("long_window", 30),
        )
    elif strategy == BaselineStrategy.RANDOM_ENTRY:
        return RandomEntryStrategy(
            entry_probability=kwargs.get("entry_probability", 0.1),
            seed=kwargs.get("seed", 42),
        )
    elif strategy == BaselineStrategy.MEAN_REVERSION:
        return MeanReversionStrategy(
            rsi_window=kwargs.get("rsi_window", 14),
            oversold=kwargs.get("oversold", 30.0),
            overbought=kwargs.get("overbought", 70.0),
        )
    else:
        raise ValueError(f"Onbekende baseline strategie: {strategy}")