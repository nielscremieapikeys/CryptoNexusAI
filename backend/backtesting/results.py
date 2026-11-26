"""Opslag en serialisatie van backtest resultaten.

Resultaten worden opgeslagen in JSON formaat met volledige metadata
voor reproduceerbaarheid en auditing.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

from backend.backtesting.models import BacktestResult, BacktestConfig, CostModel


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder die Decimal correct serialiseert."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        if is_dataclass(obj):
            return asdict(obj)
        if hasattr(obj, "value"):  # Enum
            return obj.value
        return super().default(obj)


def decimal_decoder(dct: dict) -> dict:
    """JSON decoder die Decimal strings terug zet."""
    for key, value in dct.items():
        if isinstance(value, str):
            # Probeer Decimal te detecteren (heeft decimal point of exponent)
            try:
                if "." in value or "E" in value.upper():
                    # Check if it looks like a number
                    Decimal(value)
                    dct[key] = Decimal(value)
            except:
                pass
            # Probeer datetime
            try:
                if "T" in value and ("Z" in value or "+" in value or value.count(":") >= 2):
                    dct[key] = datetime.fromisoformat(value)
            except:
                pass
        elif isinstance(value, dict):
            dct[key] = decimal_decoder(value)
    return dct


def save_backtest_result(
    result: BacktestResult,
    output_dir: str | Path,
    filename: Optional[str] = None,
) -> Path:
    """Sla backtest resultaat op als JSON bestand.

    Args:
        result: BacktestResult object
        output_dir: Directory om bestand op te slaan
        filename: Optionele bestandsnaam (default: auto gegenereerd)

    Returns:
        Path naar opgeslagen bestand
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"backtest_{result.strategy_name}_{result.symbol}_{result.interval}_{timestamp}.json"

    filepath = output_path / filename

    # Serialiseer met custom encoder
    data = asdict(result)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, cls=DecimalEncoder, indent=2, ensure_ascii=False)

    return filepath


def load_backtest_result(filepath: str | Path) -> BacktestResult:
    """Laad backtest resultaat van JSON bestand.

    Args:
        filepath: Pad naar JSON bestand

    Returns:
        BacktestResult object
    """
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f, object_hook=decimal_decoder)

    # Reconstruct nested objects
    from backend.backtesting.models import CostModel, OrderSide, PositionStatus, Interval, DataSource

    # CostModel
    if "cost_model" in data and isinstance(data["cost_model"], dict):
        data["cost_model"] = CostModel(**data["cost_model"])

    # Enums
    for key in ["interval", "data_source"]:
        if key in data and isinstance(data[key], str):
            pass  # BacktestResult gebruikt strings voor interval/data_source

    return BacktestResult(**data)


def save_backtest_config(
    config: BacktestConfig,
    output_dir: str | Path,
    filename: Optional[str] = None,
) -> Path:
    """Sla backtest configuratie op."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"backtest_config_{config.symbol}_{config.interval.value}_{timestamp}.json"

    filepath = output_path / filename

    # BacktestConfig bevat enums en datetimes
    data = asdict(config)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, cls=DecimalEncoder, indent=2, ensure_ascii=False)

    return filepath


def load_backtest_config(filepath: str | Path) -> BacktestConfig:
    """Laad backtest configuratie van JSON bestand."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f, object_hook=decimal_decoder)

    # Reconstruct enums en datetimes
    from backend.data_gateway.models import Interval, DataSource
    from backend.backtesting.models import CostModel, BaselineStrategy

    if "interval" in data and isinstance(data["interval"], str):
        data["interval"] = Interval(data["interval"])
    if "data_source" in data and isinstance(data["data_source"], str):
        data["data_source"] = DataSource(data["data_source"])
    if "cost_model" in data and isinstance(data["cost_model"], dict):
        data["cost_model"] = CostModel(**data["cost_model"])
    if "baseline" in data and isinstance(data["baseline"], str):
        data["baseline"] = BaselineStrategy(data["baseline"])
    for key in ["start_time", "end_time"]:
        if key in data and isinstance(data[key], str):
            data[key] = datetime.fromisoformat(data[key])

    return BacktestConfig(**data)


class BacktestResultStore:
    """Beheer van backtest resultaten met indexering en zoekopdrachten."""

    def __init__(self, base_dir: str | Path):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir = self.base_dir / "results"
        self.configs_dir = self.base_dir / "configs"
        self.results_dir.mkdir(exist_ok=True)
        self.configs_dir.mkdir(exist_ok=True)
        self._index_path = self.base_dir / "index.json"
        self._index = self._load_index()

    def _load_index(self) -> dict:
        """Laad index van opgeslagen resultaten."""
        if self._index_path.exists():
            try:
                with open(self._index_path, "r") as f:
                    return json.load(f)
            except:
                pass
        return {"results": [], "configs": []}

    def _save_index(self):
        """Sla index op."""
        with open(self._index_path, "w") as f:
            json.dump(self._index, f, indent=2)

    def save_result(self, result: BacktestResult, config: Optional[BacktestConfig] = None) -> tuple[Path, Optional[Path]]:
        """Sla resultaat en optioneel configuratie op."""
        result_path = save_backtest_result(result, self.results_dir)
        config_path = None
        if config:
            config_path = save_backtest_config(config, self.configs_dir)

        # Update index
        self._index["results"].append({
            "run_id": result.run_id,
            "strategy": result.strategy_name,
            "symbol": result.symbol,
            "interval": result.interval,
            "timestamp": result.timestamp.isoformat(),
            "file": result_path.name,
            "total_return": str(result.total_return),
            "sharpe": str(result.sharpe_ratio),
            "max_drawdown": str(result.max_drawdown),
            "total_trades": result.total_trades,
            "data_snapshot_id": result.data_snapshot_id,
            "code_hash": result.code_hash,
        })
        if config_path:
            self._index["configs"].append({
                "run_id": result.run_id,
                "file": config_path.name,
            })
        self._save_index()

        return result_path, config_path

    def load_result(self, run_id: str) -> Optional[BacktestResult]:
        """Laad resultaat op basis van run_id."""
        for entry in self._index["results"]:
            if entry["run_id"] == run_id:
                filepath = self.results_dir / entry["file"]
                return load_backtest_result(filepath)
        return None

    def find_results(
        self,
        strategy: Optional[str] = None,
        symbol: Optional[str] = None,
        min_sharpe: Optional[float] = None,
        max_drawdown: Optional[float] = None,
    ) -> list[dict]:
        """Zoek resultaten met filters."""
        results = self._index["results"]
        if strategy:
            results = [r for r in results if r["strategy"] == strategy]
        if symbol:
            results = [r for r in results if r["symbol"] == symbol]
        if min_sharpe is not None:
            results = [r for r in results if float(r["sharpe"]) >= min_sharpe]
        if max_drawdown is not None:
            results = [r for r in results if float(r["max_drawdown"]) <= max_drawdown]
        return sorted(results, key=lambda x: x["timestamp"], reverse=True)

    def get_best_result(
        self,
        strategy: Optional[str] = None,
        symbol: Optional[str] = None,
        metric: str = "sharpe_ratio",
    ) -> Optional[BacktestResult]:
        """Haal beste resultaat op basis van metric."""
        candidates = self.find_results(strategy, symbol)
        if not candidates:
            return None

        # Laad alle candidates en vind beste
        best = None
        best_value = Decimal("-Infinity")
        for entry in candidates:
            result = self.load_result(entry["run_id"])
            if result:
                value = getattr(result, metric, Decimal("0"))
                if value > best_value:
                    best_value = value
                    best = result
        return best


def compare_results(results: list[BacktestResult]) -> dict[str, Any]:
    """Vergelijk meerdere backtest resultaten en genereer rapport.

    Args:
        results: Lijst van BacktestResult objecten

    Returns:
        Dictionary met vergelijkingsdata
    """
    if not results:
        return {}

    comparison = {
        "count": len(results),
        "strategies": [],
        "best_by_metric": {},
    }

    metrics = [
        "total_return",
        "annualized_return",
        "sharpe_ratio",
        "sortino_ratio",
        "max_drawdown",
        "win_rate",
        "profit_factor",
        "calmar_ratio",
        "total_trades",
        "total_costs",
        "excess_return",
    ]

    for metric in metrics:
        best = max(results, key=lambda r: getattr(r, metric, Decimal("-Infinity")))
        worst = min(results, key=lambda r: getattr(r, metric, Decimal("Infinity")))
        comparison["best_by_metric"][metric] = {
            "best": {"strategy": best.strategy_name, "value": str(getattr(best, metric))},
            "worst": {"strategy": worst.strategy_name, "value": str(getattr(worst, metric))},
        }

    for r in results:
        comparison["strategies"].append({
            "name": r.strategy_name,
            "symbol": r.symbol,
            "interval": r.interval,
            "total_return": str(r.total_return),
            "sharpe": str(r.sharpe_ratio),
            "max_drawdown": str(r.max_drawdown),
            "win_rate": str(r.win_rate),
            "profit_factor": str(r.profit_factor),
            "total_trades": r.total_trades,
            "total_costs": str(r.total_costs),
            "excess_return": str(r.excess_return),
        })

    return comparison