"""Hoofd backtest engine — deterministische simulatie met fictieve transacties.

Volledig offline, geen netwerktoegang, reproduceerbare resultaten.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from typing import Callable, Optional

from backend.backtesting.models import (
    BacktestConfig,
    BacktestResult,
    CostModel,
    OrderSide,
    Position,
    PositionStatus,
    Trade,
    BaselineStrategy,
)
from backend.backtesting.baselines import BaseStrategy, get_baseline_strategy
from backend.backtesting.dataset import PointInTimeFilter, verify_no_lookahead


@dataclass(slots=True)
class EngineState:
    """Interne staat van de engine tijdens backtest."""
    capital: Decimal
    positions: list[Position]
    trades: list[Trade]
    equity_curve: list[tuple[datetime, Decimal]]  # (timestamp, equity)
    current_index: int = 0


class BacktestEngine:
    """Deterministische backtest engine."""

    def __init__(self, config: BacktestConfig):
        self.config = config
        self.cost_model = config.cost_model
        self._code_hash = self._compute_code_hash()

    def _compute_code_hash(self) -> str:
        """Bereken hash van strategiecode voor reproduceerbaarheid."""
        import inspect
        import backend.backtesting.baselines as baselines_module
        source = inspect.getsource(baselines_module)
        return hashlib.sha256(source.encode()).hexdigest()[:16]

    def run(
        self,
        candles: list,
        strategy: Optional[BaseStrategy] = None,
    ) -> BacktestResult:
        """Voer backtest uit op gegeven candles.

        Args:
            candles: Lijst van OHLCV candles (gesorteerd op tijd)
            strategy: Optionele custom strategie (default: baseline uit config)

        Returns:
            BacktestResult met alle metrics
        """
        if not candles:
            raise ValueError("Geen candles meegegeven voor backtest")

        # Gebruik baseline strategie als geen custom strategie gegeven
        if strategy is None:
            strategy = get_baseline_strategy(self.config.baseline)

        # Filter candles op daterange
        candles = self._filter_candles(candles)

        if len(candles) < 2:
            raise ValueError("Onvoldoende candles na filtering")

        # Initiale staat
        state = EngineState(
            capital=self.config.initial_capital,
            positions=[],
            trades=[],
            equity_curve=[],
            current_index=0,
        )

        # Record initiële equity
        state.equity_curve.append((candles[0].close_time, state.capital))

        # Hoofdloop
        for i, candle in enumerate(candles):
            state.current_index = i

            # 1. Check stop-loss / take-profit op open posities
            state = self._check_exit_conditions(state, candle)

            # 2. Genereer signalen voor deze candle (point-in-time)
            # Gebruik alleen data tot en met huidige candle
            signal = strategy.generate_signals(candles, i, self.config)

            # 3. Voer signalen uit
            for side, sl_pct, tp_pct in signal:
                state = self._execute_signal(state, candle, side, sl_pct, tp_pct)

            # 4. Update equity curve
            equity = self._calculate_equity(state, candle)
            state.equity_curve.append((candle.close_time, equity))

        # Sluit eventuele open posities aan het einde
        final_candle = candles[-1]
        for pos in state.positions:
            if pos.status == PositionStatus.OPEN:
                state = self._close_position(state, pos, final_candle.close, final_candle.close_time)

        # Bereken resultaten
        result = self._compute_results(state, candles, strategy.name())
        return result

    def _filter_candles(self, candles: list) -> list:
        """Filter candles op geconfigureerde daterange."""
        filtered = []
        for c in candles:
            # Alleen candles binnen [start_time, end_time]
            if c.close_time < self.config.start_time:
                continue
            if c.close_time > self.config.end_time:
                continue
            # Alleen gesloten candles gebruiken (geen look-ahead)
            if not c.is_complete:
                continue
            filtered.append(c)
        return filtered

    def _check_exit_conditions(self, state: EngineState, candle) -> EngineState:
        """Check stop-loss en take-profit voor alle open posities."""
        new_positions = []
        for pos in state.positions:
            if pos.status != PositionStatus.OPEN:
                new_positions.append(pos)
                continue

            should_close = False
            exit_price = None

            # Long positie
            if pos.side == OrderSide.BUY:
                # Stop loss
                if pos.stop_loss and candle.low <= pos.stop_loss:
                    should_close = True
                    exit_price = pos.stop_loss
                # Take profit
                elif pos.take_profit and candle.high >= pos.take_profit:
                    should_close = True
                    exit_price = pos.take_profit

            # Short positie
            else:
                # Stop loss
                if pos.stop_loss and candle.high >= pos.stop_loss:
                    should_close = True
                    exit_price = pos.stop_loss
                # Take profit
                elif pos.take_profit and candle.low <= pos.take_profit:
                    should_close = True
                    exit_price = pos.take_profit

            if should_close and exit_price:
                state = self._close_position(state, pos, exit_price, candle.close_time)
                # Na sluiting: haal de bijgewerkte positions uit de returned state
                # _close_position voegt de gesloten positie toe aan state.positions
                # We voegen deze toe aan new_positions
                # Zoek de net gesloten positie in de updated state.positions
                for p in state.positions:
                    if p.id == pos.id:
                        new_positions.append(p)
                        break
            else:
                new_positions.append(pos)

        state.positions = new_positions
        return state

    def _execute_signal(
        self,
        state: EngineState,
        candle,
        side: OrderSide,
        sl_pct: Optional[Decimal],
        tp_pct: Optional[Decimal],
    ) -> EngineState:
        """Voer een handelssignaal uit."""
        # Check of we al max posities hebben
        open_positions = [p for p in state.positions if p.status == PositionStatus.OPEN]
        if len(open_positions) >= self.config.max_positions:
            return state

        # Bereken positie grootte
        position_value = state.capital * (self.config.position_size_pct / Decimal(100))
        if position_value <= Decimal("0"):
            return state

        # Gebruik open prijs van volgende candle (of close van huidige als volgende niet bestaat)
        # In backtest gebruiken we de close van de signaal-candle + slippage
        entry_price = self.cost_model.apply_slippage(candle.close, side)

        # Bereken quantity - zorg dat we niet meer kapitaal gebruiken dan beschikbaar
        # max_quantity * entry_price + fee <= capital
        # max_quantity * entry_price * (1 + fee_rate) <= capital
        fee_rate = Decimal(self.cost_model.taker_fee_bps) / Decimal(10000)
        max_notional = state.capital / (Decimal(1) + fee_rate)
        # Gebruik ROUND_DOWN om te zorgen dat notional + fee <= capital
        quantity = (max_notional / entry_price).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
        if quantity <= Decimal("0"):
            return state

        # Bereken fees
        notional = quantity * entry_price
        fee = self.cost_model.apply_fee(notional)

        # Extra check (zou niet nodig moeten zijn door bovenstaande berekening)
        required_capital = notional + fee
        if required_capital > state.capital:
            # Alsnog te veel, verlaag quantity met 1 unit
            quantity = (quantity - Decimal("0.00000001")).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
            if quantity <= Decimal("0"):
                return state
            notional = quantity * entry_price
            fee = self.cost_model.apply_fee(notional)
            required_capital = notional + fee
            if required_capital > state.capital:
                return state

        # Bepaal stop loss / take profit prijzen
        stop_loss = None
        take_profit = None

        if sl_pct:
            if side == OrderSide.BUY:
                stop_loss = entry_price * (Decimal(1) - sl_pct / Decimal(100))
            else:
                stop_loss = entry_price * (Decimal(1) + sl_pct / Decimal(100))

        if tp_pct:
            if side == OrderSide.BUY:
                take_profit = entry_price * (Decimal(1) + tp_pct / Decimal(100))
            else:
                take_profit = entry_price * (Decimal(1) - tp_pct / Decimal(100))

        # Maak trade aan
        trade = Trade(
            timestamp=candle.close_time,
            symbol=self.config.symbol,
            side=side,
            quantity=quantity,
            price=entry_price,
            fee=fee,
            notional=notional,
            is_entry=True,
        )

        # Maak positie aan
        position = Position(
            symbol=self.config.symbol,
            side=side,
            entry_price=entry_price,
            entry_time=candle.close_time,
            quantity=quantity,
            entry_fee=fee,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trades=[trade],
        )

        # Update staat
        state.capital -= required_capital
        state.positions.append(position)
        state.trades.append(trade)

        return state

    def _close_position(
        self,
        state: EngineState,
        position: Position,
        exit_price: Decimal,
        exit_time: datetime,
    ) -> EngineState:
        """Sluit een positie en bereken PnL."""
        # Pas slippage toe
        exit_side = OrderSide.SELL if position.side == OrderSide.BUY else OrderSide.BUY
        actual_exit_price = self.cost_model.apply_slippage(exit_price, exit_side)

        # Bereken exit fee
        notional = position.quantity * actual_exit_price
        exit_fee = self.cost_model.apply_fee(notional)

        # Sluit positie
        closed_position = position.close(actual_exit_price, exit_time, exit_fee)

        # Update staat
        state.capital += notional - exit_fee
        state.trades.append(closed_position.trades[-1])  # Exit trade

        # Vervang open positie met gesloten
        new_positions = []
        for p in state.positions:
            if p.id == position.id:
                new_positions.append(closed_position)
            else:
                new_positions.append(p)
        state.positions = new_positions

        return state

    def _calculate_equity(self, state: EngineState, candle) -> Decimal:
        """Bereken huidige equity (kapitaal + waarde van open posities)."""
        equity = state.capital
        for pos in state.positions:
            if pos.status == PositionStatus.OPEN:
                # Voeg huidige waarde van positie toe (quantity * current_price)
                equity += pos.quantity * candle.close
        return equity

    def _compute_results(
        self,
        state: EngineState,
        candles: list,
        strategy_name: str,
    ) -> BacktestResult:
        """Bereken alle performance metrics."""
        if not state.equity_curve:
            return BacktestResult(strategy_name=strategy_name, symbol=self.config.symbol)

        # Equity curve data
        equity_values = [e for _, e in state.equity_curve]
        initial_equity = equity_values[0]
        final_equity = equity_values[-1]

        # Total return
        total_return = (final_equity - initial_equity) / initial_equity * Decimal(100)

        # Returns series voor Sharpe/Sortino
        returns = []
        for i in range(1, len(equity_values)):
            prev_equity = equity_values[i - 1]
            if prev_equity > Decimal("0"):
                ret = (equity_values[i] - prev_equity) / prev_equity
                returns.append(ret)

        # Annualized return (aannemend dagelijkse data voor 1h interval)
        # Voor 1h interval: ~24 candles per dag, ~365*24 per jaar
        # We gebruiken de tijdsduur van de backtest
        start_time = candles[0].close_time
        end_time = candles[-1].close_time
        days = (end_time - start_time).total_seconds() / 86400
        if days > 0:
            annualized_return = ((Decimal(1) + total_return / Decimal(100)) ** (Decimal(365) / Decimal(days)) - Decimal(1)) * Decimal(100)
        else:
            annualized_return = Decimal("0")

        # Sharpe ratio (dagelijkse returns, risk-free = 0)
        if returns:
            mean_return = sum(returns) / len(returns)
            std_return = (sum((r - mean_return) ** 2 for r in returns) / len(returns)) ** Decimal("0.5")
            if std_return > 0:
                sharpe = mean_return / std_return * (Decimal(365) ** Decimal("0.5"))
            else:
                sharpe = Decimal("0")
        else:
            sharpe = Decimal("0")
            std_return = Decimal("0")

        # Sortino ratio (alleen negatieve returns)
        negative_returns = [r for r in returns if r < 0]
        if negative_returns:
            downside_std = (sum(r ** 2 for r in negative_returns) / len(negative_returns)) ** Decimal("0.5")
            if downside_std > 0:
                sortino = mean_return / downside_std * (Decimal(365) ** Decimal("0.5"))
            else:
                sortino = Decimal("0")
        else:
            sortino = Decimal("0")

        # Max drawdown
        peak = equity_values[0]
        max_dd = Decimal("0")
        max_dd_duration = 0
        current_dd_duration = 0
        for eq in equity_values:
            if eq > peak:
                peak = eq
                current_dd_duration = 0
            else:
                current_dd_duration += 1
                dd = (peak - eq) / peak * Decimal(100)
                if dd > max_dd:
                    max_dd = dd
                if current_dd_duration > max_dd_duration:
                    max_dd_duration = current_dd_duration

        # Trade statistics
        entry_trades = [t for t in state.trades if t.is_entry]
        exit_trades = [t for t in state.trades if not t.is_entry]
        total_trades = len(state.trades)

        winning_trades = 0
        losing_trades = 0
        total_pnl = Decimal("0")
        wins = []
        losses = []

        for pos in state.positions:
            if pos.status == PositionStatus.CLOSED and pos.pnl is not None:
                total_pnl += pos.pnl
                if pos.pnl > 0:
                    winning_trades += 1
                    wins.append(pos.pnl)
                else:
                    losing_trades += 1
                    losses.append(abs(pos.pnl))

        # total_trades is already set to len(state.trades)
        win_rate = Decimal(winning_trades) / Decimal(total_trades) * Decimal(100) if total_trades > 0 else Decimal("0")
        avg_win = sum(wins) / len(wins) if wins else Decimal("0")
        avg_loss = sum(losses) / len(losses) if losses else Decimal("0")

        gross_profit = sum(wins)
        gross_loss = sum(losses)
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else Decimal("0")

        # Expectancy per trade
        expectancy = (win_rate / Decimal(100) * avg_win) - ((Decimal(100) - win_rate) / Decimal(100) * avg_loss) if total_trades > 0 else Decimal("0")

        # Cost analysis
        total_fees = sum((t.fee for t in state.trades), Decimal("0"))
        total_slippage = Decimal("0")  # Moet apart getrackt worden in trades
        total_costs = total_fees + total_slippage

        # Cost drag as bps of gross profit
        gross_return = total_pnl + total_costs
        cost_drag_bps = (total_costs / gross_return * Decimal(10000)) if gross_return > 0 else Decimal("0")

        # Volatility (annualized)
        volatility = std_return * (Decimal(365) ** Decimal("0.5")) if returns else Decimal("0")

        # VaR 95%
        if returns:
            sorted_returns = sorted(returns)
            var_index = int(len(sorted_returns) * 0.05)
            var_95 = abs(sorted_returns[var_index]) * Decimal(100) if var_index < len(sorted_returns) else Decimal("0")
        else:
            var_95 = Decimal("0")

        # Calmar ratio
        calmar = annualized_return / max_dd if max_dd > 0 else Decimal("0")

        # Buy and hold benchmark
        buy_hold_return = (candles[-1].close - candles[0].close) / candles[0].close * Decimal(100)
        excess_return = total_return - buy_hold_return

        # Data snapshot hash
        data_hash = self._compute_data_hash(candles)

        return BacktestResult(
            strategy_name=strategy_name,
            symbol=self.config.symbol,
            interval=self.config.interval.value,
            data_start=candles[0].close_time,
            data_end=candles[-1].close_time,
            cost_model=self.config.cost_model,
            total_return=total_return.quantize(Decimal("0.01")),
            annualized_return=annualized_return.quantize(Decimal("0.01")),
            sharpe_ratio=sharpe.quantize(Decimal("0.01")),
            sortino_ratio=sortino.quantize(Decimal("0.01")),
            max_drawdown=max_dd.quantize(Decimal("0.01")),
            max_drawdown_duration_days=max_dd_duration,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate.quantize(Decimal("0.01")),
            avg_win=avg_win.quantize(Decimal("0.01")),
            avg_loss=avg_loss.quantize(Decimal("0.01")),
            profit_factor=profit_factor.quantize(Decimal("0.01")),
            expectancy=expectancy.quantize(Decimal("0.01")),
            total_fees=total_fees.quantize(Decimal("0.01")),
            total_slippage=total_slippage.quantize(Decimal("0.01")),
            total_costs=total_costs.quantize(Decimal("0.01")),
            cost_drag_bps=cost_drag_bps.quantize(Decimal("0.01")),
            volatility=volatility.quantize(Decimal("0.01")),
            var_95=var_95.quantize(Decimal("0.01")),
            calmar_ratio=calmar.quantize(Decimal("0.01")),
            buy_and_hold_return=buy_hold_return.quantize(Decimal("0.01")),
            excess_return=excess_return.quantize(Decimal("0.01")),
            data_snapshot_id=data_hash,
            code_hash=self._code_hash,
            parameter_hash=self._compute_param_hash(),
        )

    def _compute_data_hash(self, candles: list) -> str:
        """Bereken hash van candle data voor reproduceerbaarheid."""
        data_str = "".join(f"{c.close_time.isoformat()}{c.close}" for c in candles)
        return hashlib.sha256(data_str.encode()).hexdigest()[:16]

    def _compute_param_hash(self) -> str:
        """Bereken hash van backtest parameters."""
        param_str = f"{self.config.symbol}{self.config.interval}{self.config.start_time}{self.config.end_time}{self.config.cost_model.maker_fee_bps}{self.config.cost_model.taker_fee_bps}{self.config.cost_model.slippage_bps}{self.config.position_size_pct}{self.config.max_positions}{self.config.allow_short}"
        return hashlib.sha256(param_str.encode()).hexdigest()[:16]


def run_backtest(
    candles: list,
    config: BacktestConfig,
    strategy: Optional[BaseStrategy] = None,
) -> BacktestResult:
    """Convenience functie om een backtest te draaien."""
    engine = BacktestEngine(config)
    return engine.run(candles, strategy)


# Import hashlib at top level
import hashlib