from dataclasses import dataclass
import polars as pl


@dataclass
class BacktestResult:
    equity_curve: pl.DataFrame
    trades: list
    final_state: object

    def final_equity(self) -> float:
        if self.equity_curve.is_empty():
            raise ValueError("Equity curve is empty")

        return self.equity_curve["equity"][-1]