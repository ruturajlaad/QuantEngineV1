import polars as pl


class PositionSizer:
    def __init__(self, capital: float):
        if not isinstance(capital, (int, float)):
            raise TypeError("capital must be a number")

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

        result = portfolio.with_columns(
            (
                pl.col("weight") * self.capital
            ).alias("target_value")
        )

        result = result.with_columns(
            (
                pl.col("target_value") / pl.col("price")
            ).alias("shares")
        )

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
        total_invested = positions["actual_value"].sum()

        return {
            "capital": self.capital,
            "total_invested": total_invested,
            "remaining_cash": self.capital - total_invested,
        }