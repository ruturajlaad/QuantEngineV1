
import math

import polars as pl


class PositionSizer:
    def __init__(self, capital: float):
        if isinstance(capital, bool) or not isinstance(capital, (int, float)):
            raise TypeError("capital must be a number")

        if not math.isfinite(capital):
            raise ValueError("capital must be finite")

        if capital <= 0:
            raise ValueError("capital must be greater than 0")

        self.capital = float(capital)

    def calculate(self, portfolio: pl.DataFrame) -> pl.DataFrame:
        required_columns = {
            "date",
            "ticker",
            "composite_score",
            "weight",
            "price",
        }

        missing = required_columns - set(portfolio.columns)

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        if portfolio.is_empty():
            raise ValueError("Portfolio dataframe is empty")

        # Validate allocation weights.
        invalid_weights = portfolio.filter(
            pl.col("weight").is_null()
            | ~pl.col("weight").is_finite()
            | (pl.col("weight") < 0)
        )

        if not invalid_weights.is_empty():
            raise ValueError(
                "Portfolio weights must be finite and non-negative"
            )

        # Validate prices.
        invalid_prices = portfolio.filter(
            pl.col("price").is_null()
            | ~pl.col("price").is_finite()
            | (pl.col("price") <= 0)
        )

        if not invalid_prices.is_empty():
            raise ValueError(
                "Prices must be finite and greater than 0"
            )

        # Calculate target allocation.
        result = portfolio.with_columns(
            (
                pl.col("weight") * self.capital
            ).alias("target_value")
        )

        # Whole-share execution: round quantities down.
        result = result.with_columns(
            (
                (pl.col("target_value") / pl.col("price"))
                .floor()
                .cast(pl.Int64)
            ).alias("shares")
        )

        # Calculate actual invested value.
        result = result.with_columns(
            (
                pl.col("shares") * pl.col("price")
            ).alias("actual_value")
        )

        return result.select([
            "date",
            "ticker",
            "composite_score",
            "weight",
            "price",
            "target_value",
            "shares",
            "actual_value",
        ])

    def summary(self, positions: pl.DataFrame) -> dict:
        total_invested = positions["actual_value"].sum() or 0.0

        return {
            "capital": self.capital,
            "total_invested": total_invested,
            "remaining_cash": self.capital - total_invested,
        }
