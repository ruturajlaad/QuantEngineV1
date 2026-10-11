from dataclasses import dataclass

import polars as pl

from backtest.executed_trade import ExecutedTrade


@dataclass
class BacktestResult:
    equity_curve: pl.DataFrame
    trades: list
    final_state: object
    executed_trades: list[ExecutedTrade] | None = None
    portfolio_history: pl.DataFrame | None = None

    def final_equity(self) -> float:
        if self.equity_curve.is_empty():
            raise ValueError("Equity curve is empty")

        return self.equity_curve["equity"][-1]