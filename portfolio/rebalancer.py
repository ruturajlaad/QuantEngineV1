
import math

import polars as pl

from backtest.trade import Trade


class PortfolioRebalancer:

    def calculate_trades(
        self,
        current: pl.DataFrame,
        target: pl.DataFrame,
        cash: float = 0.0,
    ) -> pl.DataFrame:

        current_required = {"ticker", "shares", "price"}
        target_required = {"ticker", "target_weight", "price"}

        missing_current = current_required - set(current.columns)
        missing_target = target_required - set(target.columns)

        if missing_current:
            raise ValueError(
                f"Current portfolio missing columns: {sorted(missing_current)}"
            )

        if missing_target:
            raise ValueError(
                f"Target portfolio missing columns: {sorted(missing_target)}"
            )

        if target.is_empty():
            raise ValueError("Target portfolio is empty")

        if isinstance(cash, bool) or not isinstance(cash, (int, float)):
            raise TypeError("cash must be a number")

        if not math.isfinite(cash) or cash < 0:
            raise ValueError("cash must be finite and non-negative")

        # Validate existing holdings before converting to integer shares.
        if not current.is_empty():
            invalid_shares = current.filter(
                pl.col("shares").is_null()
                | ~pl.col("shares").is_finite()
                | (pl.col("shares") < 0)
                | (pl.col("shares") != pl.col("shares").floor())
            )

            if not invalid_shares.is_empty():
                raise ValueError(
                    "Current holdings must contain non-negative whole shares"
                )

            current = current.with_columns(
                pl.col("shares").cast(pl.Int64)
            )

        # Calculate current portfolio value.
        if current.is_empty():
            position_value = 0.0
        else:
            position_value = (
                current.with_columns(
                    (pl.col("shares") * pl.col("price")).alias("current_value")
                )["current_value"].sum()
                or 0.0
            )

        portfolio_value = position_value + cash

        if portfolio_value <= 0:
            raise ValueError(
                "Total portfolio value must be greater than 0"
            )

        current_positions = (
            current.select(["ticker", "shares", "price"])
            .rename({
                "shares": "current_shares",
                "price": "current_price",
            })
        )

        target_positions = target.select([
            "ticker",
            "target_weight",
            "price",
        ])

        all_positions = (
            current_positions
            .join(
                target_positions,
                on="ticker",
                how="full",
                coalesce=True,
            )
        )

        all_positions = all_positions.with_columns([
            pl.col("current_shares").fill_null(0).cast(pl.Int64),
            pl.col("target_weight").fill_null(0.0),
        ])

        all_positions = all_positions.with_columns(
            pl.coalesce([
                pl.col("price"),
                pl.col("current_price"),
            ]).alias("price")
        )

        invalid_prices = all_positions.filter(
            pl.col("price").is_null()
            | ~pl.col("price").is_finite()
            | (pl.col("price") <= 0)
        )

        if not invalid_prices.is_empty():
            raise ValueError(
                "All positions must have a finite, positive price"
            )

        invalid_weights = all_positions.filter(
            ~pl.col("target_weight").is_finite()
            | (pl.col("target_weight") < 0)
        )

        if not invalid_weights.is_empty():
            raise ValueError(
                "Target weights must be finite and non-negative"
            )

        all_positions = all_positions.with_columns(
            (
                pl.col("target_weight") * portfolio_value
            ).alias("target_value")
        )

        # Whole-share execution: always round target quantities down.
        all_positions = all_positions.with_columns(
            (
                (pl.col("target_value") / pl.col("price"))
                .floor()
                .cast(pl.Int64)
            ).alias("target_shares")
        )

        # Both columns are now Int64, so trade quantities remain integers.
        all_positions = all_positions.with_columns(
            (
                pl.col("target_shares") - pl.col("current_shares")
            ).cast(pl.Int64).alias("trade_shares")
        )

        all_positions = all_positions.with_columns(
            pl.when(pl.col("trade_shares") > 0)
            .then(pl.lit("BUY"))
            .when(pl.col("trade_shares") < 0)
            .then(pl.lit("SELL"))
            .otherwise(pl.lit("HOLD"))
            .alias("action")
        )

        return all_positions.select([
            "ticker",
            "price",
            "current_shares",
            "target_weight",
            "target_value",
            "target_shares",
            "trade_shares",
            "action",
        ])

    def generate_trade_objects(
        self,
        current: pl.DataFrame,
        target: pl.DataFrame,
        cash: float = 0.0,
    ) -> list[Trade]:

        trade_df = self.calculate_trades(
            current=current,
            target=target,
            cash=cash,
        )

        return [
            Trade(
                ticker=row["ticker"],
                action=row["action"],
                shares=abs(row["trade_shares"]),
                price=row["price"],
            )
            for row in trade_df.iter_rows(named=True)
            if row["action"] != "HOLD"
        ]
