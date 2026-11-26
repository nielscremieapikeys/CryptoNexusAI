"""Datamodellen voor backtesting — Fase 2.

Alle modellen zijn onveranderlijk (frozen) en getypeerd.
Uitsluitend voor historische data en fictieve simulaties.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import uuid4

from backend.data_gateway.models import OHLCV, Interval, DataSource


class OrderSide(Enum):
    """Richting van een order."""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Type order voor simulatie."""
    MARKET = "market"
    LIMIT = "limit"


class PositionStatus(Enum):
    """Status van een positie."""
    OPEN = "open"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


@dataclass(frozen=True, slots=True)
class CostModel:
    """Transactiekostenmodel voor backtesting.

    Alle kosten worden als percentage van de notionele waarde uitgedrukt.
    Standaardwaarden zijn conservatieve schattingen voor spot trading op majors.
    """
    maker_fee_bps: int = 10      # 0.10% maker fee (basis points)
    taker_fee_bps: int = 10      # 0.10% taker fee
    slippage_bps: int = 5        # 0.05% slippage per trade
    latency_ms: int = 100        # Gesimuleerde latentie in ms
    funding_rate_bps_per_8h: int = 0  # Funding rate voor perpetuals (0 voor spot)

    def total_round_trip_bps(self) -> int:
        """Totale kosten voor een round-trip (open + close) in basis points."""
        return 2 * (self.taker_fee_bps + self.slippage_bps)

    def apply_fee(self, notional: Decimal, is_maker: bool = False) -> Decimal:
        """Bereken fee voor een gegeven notionele waarde."""
        fee_bps = self.maker_fee_bps if is_maker else self.taker_fee_bps
        return notional * Decimal(fee_bps) / Decimal(10000)

    def apply_slippage(self, price: Decimal, side: OrderSide) -> Decimal:
        """Pas slippage toe op prijs (gunstig voor maker, ongunstig voor taker)."""
        adj = Decimal(self.slippage_bps) / Decimal(10000)
        if side == OrderSide.BUY:
            return price * (Decimal(1) + adj)  # Koopprijs hoger
        else:
            return price * (Decimal(1) - adj)  # Verkoopprijs lager


@dataclass(frozen=True, slots=True)
class Trade:
    """Een enkele uitgevoerde trade in de backtest."""
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    symbol: str = ""
    side: OrderSide = OrderSide.BUY
    quantity: Decimal = Decimal("0")
    price: Decimal = Decimal("0")       # Uitvoeringsprijs (na slippage)
    fee: Decimal = Decimal("0")         # Betaalde fee
    notional: Decimal = Decimal("0")    # quantity * price
    signal_id: Optional[str] = None     # Koppeling aan signaal/hypothese
    is_entry: bool = True               # True = entry, False = exit

    def __post_init__(self):
        if self.timestamp.tzinfo is None:
            object.__setattr__(self, "timestamp", self.timestamp.replace(tzinfo=timezone.utc))
        # Notional is quantity * price
        object.__setattr__(self, "notional", self.quantity * self.price)


@dataclass(frozen=True, slots=True)
class Position:
    """Een open of gesloten positie."""
    id: str = field(default_factory=lambda: str(uuid4()))
    symbol: str = ""
    side: OrderSide = OrderSide.BUY     # LONG = BUY, SHORT = SELL
    entry_price: Decimal = Decimal("0")
    entry_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    quantity: Decimal = Decimal("0")
    entry_fee: Decimal = Decimal("0")
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    status: PositionStatus = PositionStatus.OPEN
    exit_price: Optional[Decimal] = None
    exit_time: Optional[datetime] = None
    exit_fee: Optional[Decimal] = None
    pnl: Optional[Decimal] = None       # Realized PnL na sluiting
    trades: list[Trade] = field(default_factory=list)

    def __post_init__(self):
        if self.entry_time.tzinfo is None:
            object.__setattr__(self, "entry_time", self.entry_time.replace(tzinfo=timezone.utc))
        if self.exit_time and self.exit_time.tzinfo is None:
            object.__setattr__(self, "exit_time", self.exit_time.replace(tzinfo=timezone.utc))

    def unrealized_pnl(self, current_price: Decimal) -> Decimal:
        """Bereken ongerealiseerde PnL voor huidige prijs."""
        if self.side == OrderSide.BUY:  # LONG
            return (current_price - self.entry_price) * self.quantity
        else:  # SHORT
            return (self.entry_price - current_price) * self.quantity

    def close(self, exit_price: Decimal, exit_time: datetime, exit_fee: Decimal) -> Position:
        """Sluit de positie en bereken realized PnL."""
        if self.side == OrderSide.BUY:  # LONG
            pnl = (exit_price - self.entry_price) * self.quantity - self.entry_fee - exit_fee
        else:  # SHORT
            pnl = (self.entry_price - exit_price) * self.quantity - self.entry_fee - exit_fee

        exit_trade = Trade(
            timestamp=exit_time,
            symbol=self.symbol,
            side=OrderSide.SELL if self.side == OrderSide.BUY else OrderSide.BUY,
            quantity=self.quantity,
            price=exit_price,
            fee=exit_fee,
            notional=self.quantity * exit_price,
            is_entry=False,
        )

        return Position(
            id=self.id,
            symbol=self.symbol,
            side=self.side,
            entry_price=self.entry_price,
            entry_time=self.entry_time,
            quantity=self.quantity,
            entry_fee=self.entry_fee,
            stop_loss=self.stop_loss,
            take_profit=self.take_profit,
            status=PositionStatus.CLOSED,
            exit_price=exit_price,
            exit_time=exit_time,
            exit_fee=exit_fee,
            pnl=pnl,
            trades=self.trades + [exit_trade],
        )


@dataclass(frozen=True, slots=True)
class DatasetSplit:
    """Splitsing van dataset in train/validation/test met walk-forward."""
    name: str
    train_start: datetime
    train_end: datetime
    val_start: datetime
    val_end: datetime
    test_start: datetime
    test_end: datetime

    def __post_init__(self):
        for attr in ["train_start", "train_end", "val_start", "val_end", "test_start", "test_end"]:
            val = getattr(self, attr)
            if val.tzinfo is None:
                object.__setattr__(self, attr, val.replace(tzinfo=timezone.utc))

    @property
    def train_days(self) -> int:
        return (self.train_end - self.train_start).days

    @property
    def val_days(self) -> int:
        return (self.val_end - self.val_start).days

    @property
    def test_days(self) -> int:
        return (self.test_end - self.test_start).days


@dataclass(frozen=True, slots=True)
class BacktestResult:
    """Resultaat van een backtest run — volledig reproduceerbaar."""
    run_id: str = field(default_factory=lambda: str(uuid4()))
    strategy_name: str = ""
    symbol: str = ""
    interval: str = ""
    data_start: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data_end: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    cost_model: CostModel = field(default_factory=CostModel)

    # Performance metrics
    total_return: Decimal = Decimal("0")
    annualized_return: Decimal = Decimal("0")
    sharpe_ratio: Decimal = Decimal("0")
    sortino_ratio: Decimal = Decimal("0")
    max_drawdown: Decimal = Decimal("0")
    max_drawdown_duration_days: int = 0

    # Trade statistics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: Decimal = Decimal("0")
    avg_win: Decimal = Decimal("0")
    avg_loss: Decimal = Decimal("0")
    profit_factor: Decimal = Decimal("0")
    expectancy: Decimal = Decimal("0")

    # Cost analysis
    total_fees: Decimal = Decimal("0")
    total_slippage: Decimal = Decimal("0")
    total_costs: Decimal = Decimal("0")
    cost_drag_bps: Decimal = Decimal("0")  # Kosten als bps van rendement

    # Risk metrics
    volatility: Decimal = Decimal("0")
    var_95: Decimal = Decimal("0")  # Value at Risk 95%
    calmar_ratio: Decimal = Decimal("0")

    # Baseline comparison
    buy_and_hold_return: Decimal = Decimal("0")
    excess_return: Decimal = Decimal("0")

    # Metadata
    data_snapshot_id: str = ""           # Hash van gebruikte data
    code_hash: str = ""                  # Hash van strategiecode
    parameter_hash: str = ""             # Hash van parameters
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    notes: str = ""

    def __post_init__(self):
        for attr in ["data_start", "data_end", "timestamp"]:
            val = getattr(self, attr)
            if val.tzinfo is None:
                object.__setattr__(self, attr, val.replace(tzinfo=timezone.utc))


class BaselineStrategy(Enum):
    """Beschikbare baseline strategieën voor vergelijking."""
    BUY_AND_HOLD = "buy_and_hold"
    SIMPLE_TREND = "simple_trend"       # SMA crossover
    RANDOM_ENTRY = "random_entry"       # Willekeurige instap met vaste seed
    MEAN_REVERSION = "mean_reversion"   # RSI-based mean reversion


@dataclass(frozen=True, slots=True)
class BacktestConfig:
    """Configuratie voor een backtest run."""
    symbol: str
    interval: Interval
    data_source: DataSource
    start_time: datetime
    end_time: datetime
    cost_model: CostModel = field(default_factory=CostModel)
    initial_capital: Decimal = Decimal("10000")
    position_size_pct: Decimal = Decimal("10")  # % van kapitaal per trade
    max_positions: int = 1
    allow_short: bool = False
    stop_loss_pct: Optional[Decimal] = None
    take_profit_pct: Optional[Decimal] = None
    baseline: BaselineStrategy = BaselineStrategy.BUY_AND_HOLD
    random_seed: int = 42

    def __post_init__(self):
        for attr in ["start_time", "end_time"]:
            val = getattr(self, attr)
            if val.tzinfo is None:
                object.__setattr__(self, attr, val.replace(tzinfo=timezone.utc))